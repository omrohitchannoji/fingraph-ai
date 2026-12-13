"""Reproducible initial evidence benchmark; no Bedrock or laundering-classifier claims."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from app.schema import Transaction
from app.config import Settings
from app.graph import Graph
from app.retrieval import Retriever


def build(rows):
    incident, outgoing = defaultdict(list), defaultdict(list)
    for row in rows:
        incident[row.from_id].append(row)
        if row.to_id != row.from_id:
            incident[row.to_id].append(row)
        outgoing[row.from_id].append(row)
    cases = []
    # Gold IDs are computed directly from source fields, not retrieval output.
    for account in sorted(incident):
        if 2 <= len(incident[account]) <= 5:
            cases.append({'kind':'account', 'query':f'Find all transfers involving {account}',
                          'expected':sorted({r.txn_id for r in incident[account]})})
        if len(cases) == 30:
            break
    seen_pairs = set()
    for first in sorted(rows, key=lambda r:r.txn_id):
        for second in outgoing[first.to_id]:
            if (first.from_id != first.to_id and second.to_id not in (first.from_id, first.to_id)
                    and first.currency == second.currency and 0 <= (second.timestamp-first.timestamp).total_seconds() <= 86400):
                pair = (first.from_id, second.to_id)
                if pair in seen_pairs:
                    continue
                seen_pairs.add(pair)
                cases.append({'kind':'path', 'query':f'Trace transfers from {pair[0]} to {pair[1]}',
                              'source':pair[0], 'target':pair[1], 'expected':[first.txn_id,second.txn_id]})
                break
        if len(cases) == 35:
            break
    for i in range(5):
        account = f'ABSENT-IBM-ACCOUNT-{i}'
        assert account not in incident
        cases.append({'kind':'absent', 'query':f'Find transfers involving {account}', 'expected':[]})
    if len(cases) != 40:
        raise ValueError('Not enough source scenarios to build 40 cases')
    return cases


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['lexical','semantic'], default='lexical')
    parser.add_argument('--report-tag', choices=['baseline','scoped'], default='baseline')
    args = parser.parse_args()
    path = Path('runtime/aml/scenarios/prepared/transactions.json')
    rows = [Transaction.model_validate(r) for r in json.loads(path.read_text())]
    cases = build(rows)
    directory = Path('runtime/aml/benchmark'); directory.mkdir(exist_ok=True)
    frozen = directory / 'questions.json'
    payload = json.dumps(cases, indent=2) + '\n'
    if frozen.exists() and frozen.read_text() != payload:
        raise ValueError('Frozen questions differ; create an explicit new benchmark version')
    frozen.write_text(payload)
    graph = Graph(rows)
    retriever = Retriever(graph, Settings(embedding_mode=args.mode, bedrock_enrichment=False))
    if args.mode == 'semantic' and retriever.status != 'semantic_faiss':
        raise RuntimeError('Semantic benchmark cannot silently fall back')
    details = []
    for i, case in enumerate(cases):
        result = retriever.hybrid(case['query'], top_k=20)
        predicted = {r['txn_id'] for r in result['evidence']}
        expected = set(case['expected'])
        item = {'case':i, 'kind':case['kind'], 'returned':len(predicted),
                'expected':len(expected), 'hits':len(expected & predicted),
                'recall':len(expected & predicted)/len(expected) if expected else None,
                'precision':len(expected & predicted)/len(predicted) if predicted and case['kind']=='account' else None,
                'correct_empty':not predicted if not expected else None}
        if case['kind'] == 'path':
            paths = graph.paths(case['source'], case['target'])
            item['gold_path_found'] = any(p['transaction_ids'] == case['expected'] for p in paths['paths'])
            item['path_search_truncated'] = paths['truncated']
        details.append(item)
    positive = [r for r in details if r['recall'] is not None]
    accounts = [r for r in details if r['kind']=='account']
    report = {'retrieval_mode':retriever.status, 'records':len(rows), 'questions':len(cases),
              'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
              'questions_sha256':hashlib.sha256(payload.encode()).hexdigest(),
              'recall_at_20':sum(r['recall'] for r in positive)/len(positive),
              'account_precision_at_20':sum(r['precision'] or 0 for r in accounts)/len(accounts),
              'correct_empty_answers':sum(r['correct_empty'] is True for r in details),
              'absent_questions':5, 'gold_paths_found':sum(r.get('gold_path_found',False) for r in details),
              'path_questions':5, 'cases':details,
              'limitations':['40 template-generated cases with source-derived gold; not human-reviewed generalization evidence.',
                             'Account questions allow all incident rows; path cases score one known valid path, not exhaustive relevance.',
                             'Absent-account cases measure retrieval emptiness, not live-agent abstention.',
                             'No live agent, laundering accuracy, or real financial narrative evaluation.']}
    suffix = '' if args.report_tag == 'baseline' else '_' + args.report_tag
    target = Path(f'evaluation/results/ibm_questions_{args.mode}{suffix}.json')
    if target.exists():
        raise ValueError('Report exists; preserve the previous run rather than overwrite it')
    target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='cases'},indent=2))


if __name__ == '__main__':
    main()
