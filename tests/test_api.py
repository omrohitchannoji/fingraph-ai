"""HTTP failure contracts with injected dependencies; no AWS or database connections."""
import importlib
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient
from app.service import ProjectionUnavailable, Service


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr('app.service.Enricher', lambda *args: SimpleNamespace(status='unavailable'))
    main = importlib.import_module('app.main')
    monkeypatch.setattr(main.config, 'admin_token', 'test-only-token')
    main.calls.clear()
    # No lifespan context: each endpoint uses controlled dependencies supplied below.
    client = TestClient(main.app, raise_server_exceptions=False)
    yield main, client
    client.close()
    main.calls.clear()


def unavailable(*args, **kwargs):
    raise ProjectionUnavailable('internal sensitive diagnostic')


@pytest.mark.parametrize('method,path,payload', [
    ('get','/api/status',None), ('get','/api/graph',None),
    ('get','/api/transactions',None), ('post','/api/scan',{}),
    ('post','/api/investigate',{'query':'Find transfers','mode':'explore'})])
def test_projection_failure_is_safe_json(api, monkeypatch, method, path, payload):
    main, client = api
    monkeypatch.setattr(main, 'service', SimpleNamespace(snapshot=unavailable, investigate=unavailable))
    response = client.request(method, path, json=payload) if payload is not None else client.get(path)
    assert response.status_code == 503
    assert isinstance(response.json()['detail'], str)
    assert 'sensitive' not in response.text
    assert client.get('/api/health').status_code == 200


def test_failed_investigation_releases_slot(api, monkeypatch):
    main, client = api
    fake = SimpleNamespace(investigate=unavailable)
    monkeypatch.setattr(main, 'service', fake)
    body = {'query':'Find transfers', 'mode':'explore'}
    assert client.post('/api/investigate', json=body).status_code == 503
    fake.investigate = lambda *args: {'status':'insufficient_evidence'}
    assert client.post('/api/investigate', json=body).status_code == 200


def test_admin_auth_and_invalid_input(api):
    _, client = api
    assert client.get('/api/history').status_code == 401
    assert client.get('/api/history', headers=[(b'authorization', b'Bearer \xff')]).status_code == 401
    assert client.post('/api/ingest', json=[]).status_code == 401
    auth = {'Authorization':'Bearer test-only-token'}
    assert client.post('/api/ingest', headers=auth, json=[]).status_code == 422
    assert client.post('/api/ingest', headers=auth, json=[{'txn_id':'invalid'}]).status_code == 422
    assert client.post('/api/investigate', json={'query':'  '}).status_code == 422


def test_refresh_failure_does_not_publish_stale_snapshot(monkeypatch, caplog):
    from app.config import Settings
    monkeypatch.setattr('app.service.Enricher', lambda *args: None)
    service = Service(SimpleNamespace(), Settings(embedding_mode='lexical'))
    service.graph, service.retriever = 'old graph', 'old index'
    def fail():
        raise ValueError('secret connection detail')
    monkeypatch.setattr(service, 'refresh', fail)
    with pytest.raises(ProjectionUnavailable):
        service.snapshot()
    assert 'secret connection detail' not in caplog.text
    monkeypatch.setattr(service, 'refresh', lambda: None)
    assert service.snapshot() == ('old graph', 'old index')
