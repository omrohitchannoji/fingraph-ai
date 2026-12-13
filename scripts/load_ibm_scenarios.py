"""Load prepared transaction records, rebuild projections, and record local verification."""
import json
import time
from pathlib import Path
from app.config import settings
from app.db import Ledger
from app.schema import Transaction
from app.service import Service


def main():
    config = settings()
    rows = json.loads(Path('runtime/aml/scenarios/prepared/transactions.json').read_text())
    records = [Transaction.model_validate(row) for row in rows]
    ledger = Ledger(config.database_url)
    existing = ledger.records(config.max_snapshot_records)
    if len({r.txn_id for r in existing} | {r.txn_id for r in records}) > config.max_snapshot_records:
        raise ValueError('Import would exceed snapshot capacity')
    start = time.monotonic()
    service = Service(ledger, config)
    result = service.ingest(records)
    graph, retriever = service.snapshot()
    ids = {r.txn_id for r in records}
    assert ids <= set(graph.records)
    replay = ledger.ingest(records)
    assert replay['duplicates'] == len(records) and replay['inserted'] == 0
    ledger.engine.dispose()
    assert ids <= {r.txn_id for r in ledger.records(config.max_snapshot_records)}
    report = {'import': result, 'replay': replay, 'total_transactions': len(graph.records),
              'retrieval': retriever.status, 'extraction': service.enricher.status,
              'snapshot': graph.version, 'elapsed_seconds': round(time.monotonic()-start, 2),
              'scope': 'Local PostgreSQL load, projection build, duplicate replay, reconnect persistence. No live Bedrock call.'}
    Path('evaluation/results/ibm_import.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
