import json
from pathlib import Path
from decimal import Decimal
import pytest
from pydantic import ValidationError
from app.schema import Transaction
from app.config import Settings
from app.graph import Graph
from app.detectors import scan
from app.retrieval import Retriever
from app.agent import Investigator


@pytest.fixture
def records():
    return [Transaction.model_validate(r) for r in json.loads(Path('fixtures/development.json').read_text())]


@pytest.fixture
def graph(records):
    return Graph(records)


def test_money_and_time_validation(records):
    for invalid in ['NaN', '-1', '0', '1.234']:
        with pytest.raises(ValidationError):
            Transaction.model_validate({**records[0].model_dump(), 'amount': invalid})
    with pytest.raises(ValidationError):
        Transaction.model_validate({**records[0].model_dump(), 'timestamp': '2026-01-01T00:00:00'})
    assert records[0].amount == Decimal('15000')


def test_temporal_path_and_reverse(graph):
    paths = graph.paths('D-START', 'D-END')['paths']
    assert paths[0]['transaction_ids'] == ['D-P1', 'D-P2']
    assert graph.paths('D-END', 'D-START')['paths'] == []


def test_temporal_order_rejects_topological_only_path(records):
    records = [r.model_copy(update={'timestamp': records[0].timestamp}) if r.txn_id == 'D-P2' else r for r in records]
    assert Graph(records).paths('D-START', 'D-END')['paths'] == []


def test_neighbors_include_incoming(graph):
    assert set(graph.neighbors('D-HUB')['transaction_ids']) == {'D-I1', 'D-I2', 'D-I3'}


def test_rule_positives_and_outside_window(graph):
    alerts = scan(graph)['alerts']
    assert {a['account'] for a in alerts if a['pattern'] == 'structuring'} == {'D-S'}
    assert {a['account'] for a in alerts if a['pattern'] == 'fan_in'} == {'D-HUB', 'D-MERCHANT'}
    assert {a['account'] for a in alerts if a['pattern'] == 'fan_out'} == {'D-S', 'D-DIST'}
    assert any(a['pattern'] == 'circular' and a['transaction_ids'] == ['D-C1', 'D-C2', 'D-C3'] for a in alerts)
    assert not scan(graph, account='D-W')['alerts']
    # Deliberately legitimate merchant collections are a documented heuristic false positive.
    assert scan(graph, 'fan_in', 'D-MERCHANT')['alerts']


def test_hybrid_and_rebuild(graph, records, tmp_path):
    config = Settings(embedding_mode='lexical', index_dir=tmp_path)
    r = Retriever(graph, config)
    result = r.hybrid('Trace D-START to D-END')
    assert {'D-P1', 'D-P2'} <= {x['txn_id'] for x in result['evidence']}
    assert Graph(list(reversed(records))).version == graph.version
    assert not r.hybrid('xxxxxxxxunknownzz')['evidence']


class ScriptedProvider:
    """Test double only. Never used in the public application."""
    def __init__(self, responses):
        self.responses = iter(responses)
        self.messages = []
    def converse(self, messages):
        self.messages.append(list(messages))
        name, args = next(self.responses)
        return {'output': {'message': {'role': 'assistant', 'content': [{'toolUse': {'toolUseId': str(len(self.messages)), 'name': name, 'input': args}}]}}, 'usage': {'inputTokens': 10, 'outputTokens': 5}}


def test_agent_observes_tools_and_finishes(graph, tmp_path):
    config = Settings(index_dir=tmp_path)
    provider = ScriptedProvider([('trace_path', {'source':'D-START','target':'D-END'}), ('finish',{'status':'evidence_found','transaction_ids':['D-P1','D-P2']})])
    result = Investigator(graph, Retriever(graph,config),config,provider).run('Trace D-START to D-END')
    assert result['stop_reason'] == 'completed'
    assert len(result['evidence']) == 2
    assert 'toolResult' in provider.messages[1][-1]['content'][0]


def test_unknown_citation_rejected(graph, tmp_path):
    config=Settings(index_dir=tmp_path, max_agent_steps=1)
    provider=ScriptedProvider([('finish',{'status':'evidence_found','transaction_ids':['INVENTED']})])
    result=Investigator(graph,Retriever(graph,config),config,provider).run('question')
    assert result['status']=='insufficient_evidence'
    assert result['evidence']==[]
    assert 'not observed' in result['actions'][0]['output']['error']


def test_missing_model_does_not_fake_agent(graph,tmp_path):
    config=Settings(bedrock_model_id='',index_dir=tmp_path)
    result=Investigator(graph,Retriever(graph,config),config).run('query')
    assert result['stop_reason']=='provider_unavailable'
    assert not result['actions']


def test_explicit_accounts_exclude_unrelated_networks(graph, tmp_path):
    retriever = Retriever(graph, Settings(embedding_mode='lexical', index_dir=tmp_path))
    result = retriever.hybrid('Trace the time-ordered path from D-START to D-END.', top_k=12)
    assert {r['txn_id'] for r in result['evidence']} == {'D-P1', 'D-P2'}


def test_visualization_ids_do_not_collide(graph):
    exported = graph.export()
    identifiers = [item['data']['id'] for item in exported['nodes'] + exported['edges']]
    assert len(identifiers) == len(set(identifiers))
    assert {e['data']['txn_id'] for e in exported['edges']} == set(graph.records)


def test_finish_rejects_unobserved_alert_and_path_ids(graph, tmp_path):
    config = Settings(index_dir=tmp_path, max_agent_steps=1)
    for field, value in [('alert_ids', ['invented']), ('path_ids', ['invented'])]:
        provider = ScriptedProvider([('finish', {'status':'evidence_found', field:value})])
        result = Investigator(graph, Retriever(graph, config), config, provider).run('question')
        assert result['status'] == 'insufficient_evidence'
        assert not result['alerts'] and not result['paths']


def test_invalid_account_and_empty_query_validation():
    from app.schema import InvestigationRequest, NeighborsArgs
    with pytest.raises(ValidationError):
        InvestigationRequest(query='  ')
    with pytest.raises(ValidationError):
        NeighborsArgs(account='x' * 81)


def test_direct_account_scope_preserves_network_option(graph, tmp_path):
    retriever = Retriever(graph, Settings(embedding_mode='lexical', index_dir=tmp_path))
    direct = retriever.hybrid('Show transfers involving D-A', top_k=20)
    assert {r['txn_id'] for r in direct['evidence']} == {'D-C1', 'D-C3'}
    network = retriever.hybrid('Show transfers involving D-A', top_k=20, scope='network')
    assert 'D-C2' in {r['txn_id'] for r in network['evidence']}
    assert retriever.hybrid('Show transfers involving D-A', top_k=1)['truncated']
    assert 'D-C2' in {r['txn_id'] for r in retriever.hybrid('Trace circular transfers involving D-A')['evidence']}


def test_unknown_accounts_do_not_call_similarity_search(graph, tmp_path, monkeypatch):
    retriever = Retriever(graph, Settings(embedding_mode='lexical', index_dir=tmp_path))
    def unexpected(*args):
        raise AssertionError('Unknown accounts must not trigger similarity search')
    monkeypatch.setattr(retriever, 'vector_search', unexpected)
    for query, ids in [('Find transfers involving ACC-404', []),
                       ('Trace D-A to D-MISSING', []),
                       ('Find transfers', ['unlisted'])]:
        result = retriever.hybrid(query, account_ids=ids)
        assert result['reason'] == 'unknown_account' and not result['evidence']


def test_unknown_guard_preserves_general_search_and_case_insensitivity(graph, tmp_path):
    retriever = Retriever(graph, Settings(embedding_mode='lexical', index_dir=tmp_path))
    assert retriever.hybrid('Trade settlement')['evidence']
    assert retriever.hybrid('Explain transaction D-P1').get('reason') != 'unknown_account'
    assert retriever.hybrid('Show transfers involving d-a on 2026-08-01')['evidence']
    assert retriever.hybrid('Find transfers', account_ids=['D-A'], scope='direct')['evidence']
