"""Idempotent seed. Deliberately does not reset or drop any database."""
import argparse
import json
from pathlib import Path
from app.config import settings
from app.db import Ledger
from app.schema import Transaction

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--split', choices=['development', 'evaluation'], default='development')
    args = parser.parse_args()
    records = [Transaction.model_validate(r) for r in json.loads(Path(f'fixtures/{args.split}.json').read_text())]
    print(Ledger(settings().database_url).ingest(records))

if __name__ == '__main__':
    main()
