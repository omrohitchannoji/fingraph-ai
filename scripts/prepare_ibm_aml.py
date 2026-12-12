"""Prepare a bounded IBM CSV import, with labels in a separate evaluation file."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from app.schema import Transaction

HEADER = ['Timestamp', 'From Bank', 'Account', 'To Bank', 'Account',
          'Amount Received', 'Receiving Currency', 'Amount Paid',
          'Payment Currency', 'Payment Format', 'Is Laundering']


def prepare(source, output, limit, assume_utc):
    if not assume_utc:
        raise ValueError('Source timestamps have no zone. Explicitly acknowledge --assume-utc.')
    if not 1 <= limit <= 10000:
        raise ValueError('limit must be 1-10000')
    with source.open('rb') as handle:
        digest = hashlib.file_digest(handle, 'sha256').hexdigest()
    records, labels, excluded = [], {}, Counter()
    examined = 0
    with source.open(newline='', encoding='utf-8-sig') as handle:
        rows = csv.reader(handle)
        if next(rows) != HEADER:
            raise ValueError('Unexpected IBM CSV header; refusing ambiguous account mapping')
        for line, row in enumerate(rows, 2):
            examined += 1
            if len(row) != len(HEADER):
                raise ValueError(f'Malformed row at line {line}')
            if row[6] != 'US Dollar' or row[8] != 'US Dollar':
                excluded['non_usd_or_fx'] += 1
                continue
            if Decimal(row[5]) != Decimal(row[7]):
                excluded['different_received_paid_amount'] += 1
                continue
            if Decimal(row[7]) <= 0:
                excluded['nonpositive_amount'] += 1
                continue
            if row[10] not in ('0', '1'):
                raise ValueError(f'Invalid label at line {line}')
            # Include bank + account; length-prefix encoding avoids ambiguous concatenation.
            def account(bank, number):
                return 'IBM-' + hashlib.sha256(json.dumps([bank, number]).encode()).hexdigest()[:32]
            record = Transaction(
                txn_id=f'IBM-{digest[:16]}-{line}',
                from_id=account(row[1], row[2]), to_id=account(row[3], row[4]),
                amount=row[7], currency='USD',
                timestamp=datetime.strptime(row[0], '%Y/%m/%d %H:%M').replace(tzinfo=timezone.utc),
                memo='Source payment format: ' + row[9],
                source='ibm-aml-data-synthetic', batch='ibm-' + digest[:16])
            records.append(record.model_dump(mode='json'))
            labels[record.txn_id] = {'is_laundering': int(row[10]), 'source_line': line}
            if len(records) == limit:
                break
    manifest = {'source_file': source.name, 'source_sha256': digest,
                'source_url': 'https://github.com/IBM/AML-Data',
                'data_license': 'CDLA-Sharing-1.0', 'synthetic': True,
                'selection': 'First eligible rows in source order; integration sample, not an independent benchmark or complete network.',
                'timestamp_policy': 'Naive source timestamps interpreted as UTC by explicit caller assumption; original timezone unverified.',
                'memo_policy': 'Structured payment format only; no original narrative or invented devices/IPs.',
                'requested': limit, 'selected': len(records), 'rows_examined': examined,
                'excluded': dict(excluded), 'labels_separate': True}
    output.mkdir(parents=True, exist_ok=False)
    for name, value in [('transactions.json', records), ('evaluation_labels.json', labels), ('manifest.json', manifest)]:
        (output / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path, help='New directory, preferably under ignored runtime/')
    parser.add_argument('--limit', type=int, default=5000)
    parser.add_argument('--assume-utc', action='store_true')
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.output, args.limit, args.assume_utc), indent=2))
