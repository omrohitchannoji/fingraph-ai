"""Small synthetic pattern/retrieval evaluation. No LLM calls or labels in retrieval."""
import json
import argparse
from pathlib import Path
from app.schema import Transaction
from app.graph import Graph
from app.detectors import scan
from app.config import Settings
from app.retrieval import Retriever

def main():
    p=argparse.ArgumentParser();p.add_argument('--split',choices=['development','evaluation'],default='evaluation');a=p.parse_args()
    records=[Transaction.model_validate(r) for r in json.loads(Path(f'fixtures/{a.split}.json').read_text())]
    labels=json.loads(Path(f'evaluation/{a.split}_labels.json').read_text())
    graph=Graph(records);retriever=Retriever(graph,Settings())
    alerts=scan(graph)['alerts'];rules={}
    for pattern in ('structuring','fan_in','fan_out'):
        expected=set(labels[pattern]);predicted={x['account'] for x in alerts if x['pattern']==pattern};tp=len(expected & predicted)
        rules[pattern]={'precision':tp/max(1,len(predicted)), 'recall':tp/max(1,len(expected)), 'expected_accounts':len(expected), 'predicted_accounts':len(predicted)}
    metrics={}
    for mode in ('vector_only','hybrid'):
        recalls=[];rr=[]
        for case in labels['retrieval_queries']:
            result=retriever.vector_search(case['query'],5) if mode=='vector_only' else retriever.hybrid(case['query'],5)['evidence']
            ids=[r['txn_id'] for r in result];expected=set(case['relevant']);recalls.append(len(set(ids)&expected)/len(expected));rr.append(next((1/(i+1) for i,x in enumerate(ids) if x in expected),0))
        metrics[mode]={'recall_at_5':sum(recalls)/len(recalls),'mrr':sum(rr)/len(rr),'queries':len(rr)}
    result={'split':a.split,'records':len(records),'retrieval_mode':retriever.status,'pattern_matching':rules,'retrieval':metrics,'limitations':['Synthetic fixtures share templates across splits; not independent generalization evidence.','Pattern labels describe topology, not real fraud. Legitimate merchant collections intentionally match fan-in.','Only two retrieval queries; insufficient for broad claims. No generation quality or live agent measurement in this run.']}
    Path('evaluation/results').mkdir(exist_ok=True)
    Path(f'evaluation/results/{a.split}.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
