"""Select whole weak components of the eligible USD graph without consulting labels."""
import argparse
import csv
import hashlib
import json
from decimal import Decimal
from pathlib import Path
from scripts.prepare_ibm_aml import HEADER, prepare


def eligible(row):
    if len(row) != len(HEADER):
        raise ValueError('Malformed source row')
    return (row[6] == row[8] == 'US Dollar' and
            Decimal(row[5]) == Decimal(row[7]) and Decimal(row[7]) > 0)


def select(source, output, expected_bytes, limit=5000):
    if source.stat().st_size != expected_bytes:
        raise ValueError('Source size differs from publisher listing; finish download first')
    if not 3 <= limit <= 10000:
        raise ValueError('limit must be 3-10000')
    parent, counts = {}, {}
    def root(key):
        if key not in parent:
            parent[key] = key
            counts[key] = 0
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key
    def rows():
        with source.open(newline='', encoding='utf-8-sig') as handle:
            reader = csv.reader(handle)
            if next(reader) != HEADER:
                raise ValueError('Unexpected source header')
            yield from enumerate(reader, 2)
    total = accepted = 0
    for _, row in rows():
        total += 1
        if not eligible(row):
            continue
        accepted += 1
        a, b = root((row[1], row[2])), root((row[3], row[4]))
        if a != b:
            if counts[a] < counts[b]:
                a, b = b, a
            parent[b] = a
            counts[a] += counts.pop(b)
        counts[a] += 1
    chosen, selected = set(), 0
    for key, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        if count >= 3 and selected + count <= limit:
            chosen.add(key)
            selected += count
    if not chosen:
        raise ValueError('No complete components fit budget; do not truncate a component silently')
    output.mkdir(parents=True, exist_ok=False)
    subset = output / 'selected-source.csv'
    source_lines = []
    with subset.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.writer(handle)
        writer.writerow(HEADER)
        for line, row in rows():
            if eligible(row) and root((row[1], row[2])) in chosen:
                writer.writerow(row)
                source_lines.append(line)
    with source.open('rb') as handle:
        digest = hashlib.file_digest(handle, 'sha256').hexdigest()
    prepared = prepare(subset, output / 'prepared', limit, True)
    assert prepared['selected'] == selected
    report = {'source_file': source.name, 'source_bytes': expected_bytes,
              'source_sha256': digest, 'total_rows': total, 'eligible_rows': accepted,
              'selected_rows': selected, 'selected_components': len(chosen),
              'component_sizes': sorted([counts[key] for key in chosen], reverse=True),
              'policy': 'Largest whole weak components that fit budget, minimum 3 transfers; no label-based selection.',
              'limitations': ['Components complete only within positive equal-amount USD graph.',
                             'Large components excluded; not representative of prevalence or full-network recall.',
                             'Source timestamps assumed UTC; benchmark questions not yet reviewed.'],
              'original_source_lines_in_subset_order': source_lines}
    (output / 'selection.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'original_source_lines_in_subset_order'}, indent=2))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--expected-bytes', type=int, required=True)
    parser.add_argument('--limit', type=int, default=5000)
    args = parser.parse_args()
    select(args.source, args.output, args.expected_bytes, args.limit)
