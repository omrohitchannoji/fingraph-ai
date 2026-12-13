"""Verify a running local API against the development fixture, without Bedrock calls.

Run from the repository root: python -m scripts.verify_semantic_api
Creates five saved investigations. Requires semantic models and seeded PostgreSQL.
"""
import json
from pathlib import Path
import httpx
from app.config import settings


def main():
    cases = [
        ('circular', 'Investigate the circular network involving D-A', {'D-C1', 'D-C2', 'D-C3'}),
        ('structuring', 'Investigate transfers from D-S', {'D-S1', 'D-S2', 'D-S3'}),
        ('fan_in', 'Investigate incoming transfers to D-HUB', {'D-I1', 'D-I2', 'D-I3'}),
        ('fan_out', 'Investigate outgoing transfers from D-DIST', {'D-O1', 'D-O2', 'D-O3'}),
        ('lineage', 'Trace transfers from D-START to D-END', {'D-P1', 'D-P2'}),
    ]
    results = []
    headers = {'Authorization': 'Bearer ' + settings().admin_token}
    with httpx.Client(base_url='http://127.0.0.1:8000', timeout=180) as client:
        response = client.get('/api/status'); response.raise_for_status()
        status = response.json()
        assert status['retrieval'] == 'semantic_faiss', status
        assert status['extraction'] == 'ready', status
        assert client.get('/api/history').status_code == 401
        for name, query, expected in cases:
            response = client.post('/api/investigate', json={'query': query, 'mode': 'explore'})
            response.raise_for_status(); result = response.json()
            ids = {r['txn_id'] for r in result['evidence']}
            assert expected <= ids, (name, ids)
            assert result['retrieval_mode'] == 'semantic_faiss'
            assert result['stop_reason'] == 'exploration_only'
            saved = client.get('/api/history/' + result['id'], headers=headers)
            saved.raise_for_status()
            assert saved.json() == result, name
            elements = result['graph']['nodes'] + result['graph']['edges']
            graph_ids = [e['data']['id'] for e in elements]
            assert len(graph_ids) == len(set(graph_ids)), name
            results.append({'case': name, 'expected_ids': sorted(expected), 'returned_ids': sorted(ids), 'history_roundtrip': True})
    report = {'scope': 'Synthetic fixture semantic retrieval and history; not live agent or detector accuracy.', 'status': status, 'cases': results, 'unauthenticated_history': 401}
    target = Path('evaluation/results/semantic_api_checkpoint.json')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('PASS: five semantic API cases, graph IDs, and protected history roundtrips')


if __name__ == '__main__':
    main()
