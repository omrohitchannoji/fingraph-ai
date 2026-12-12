"""Replay fixture records through the same authenticated ingestion API."""
import argparse
import json
import os
import time
from pathlib import Path
import httpx

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--url', default='http://localhost:8000')
    p.add_argument('--interval', type=float, default=1)
    args = p.parse_args()
    token = os.environ.get('ADMIN_TOKEN')
    if not token:
        raise SystemExit('Set ADMIN_TOKEN in the process environment')
    with httpx.Client(timeout=30) as client:
        for record in json.loads(Path('fixtures/development.json').read_text()):
            response = client.post(args.url + '/api/ingest', json=[record], headers={'Authorization': 'Bearer ' + token})
            response.raise_for_status()
            print(record['txn_id'], response.json())
            time.sleep(max(0, args.interval))

if __name__ == '__main__':
    main()
