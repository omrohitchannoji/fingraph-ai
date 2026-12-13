"""Combine benign components with bounded, label-stratified account neighborhoods."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from scripts.prepare_ibm_aml import HEADER, prepare
from scripts.select_ibm_networks import eligible


def main():
    source = Path('runtime/aml/HI-Small-complete.csv')
    with source.open('rb') as handle:
        digest = hashlib.file_digest(handle, 'sha256').hexdigest()
    if digest != 'b19d39f515523373f991b689c07e11e7b0b95c17a2c27a87d91584ae16c5b040':
        raise ValueError('Unexpected source revision')
    def rows():
        with source.open(newline='', encoding='utf-8-sig') as handle:
            reader = csv.reader(handle)
            if next(reader) != HEADER:
                raise ValueError('Header mismatch')
            yield from enumerate(reader, 2)
    degree, positives = Counter(), []
    for line, row in rows():
        if eligible(row):
            a, b = (row[1], row[2]), (row[3], row[4])
            degree[a] += 1
            degree[b] += 1
            if row[10] == '1':
                positives.append((line, a, b))
    anchors, accounts, bound = [], set(), 0
    for line, a, b in positives:
        added = {a, b} - accounts
        cost = sum(degree[x] for x in added)
        if cost <= 250 and bound + cost <= 4000 and added:
            anchors.append(line); accounts.update(added); bound += cost
        if len(anchors) == 20:
            break
    if len(anchors) < 10:
        raise ValueError('Insufficient bounded positive neighborhoods')
    benign = json.loads(Path('runtime/aml/connected/selection.json').read_text())
    selected = set(benign['original_source_lines_in_subset_order'])
    out = Path('runtime/aml/scenarios')
    out.mkdir(exist_ok=False)
    lines = []
    with (out / 'selected-source.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.writer(handle); writer.writerow(HEADER)
        for line, row in rows():
            if eligible(row) and (line in selected or (row[1], row[2]) in accounts or (row[3], row[4]) in accounts):
                writer.writerow(row); lines.append(line)
    if len(lines) > 9000:
        raise ValueError('Selection exceeded runtime budget')
    prepare(out / 'selected-source.csv', out / 'prepared', 10000, True)
    labels = json.loads((out / 'prepared/evaluation_labels.json').read_text())
    report = {'source_sha256': digest, 'selected_rows': len(lines), 'positive_anchors': len(anchors),
              'positive_rows': sum(v['is_laundering'] for v in labels.values()),
              'selection': '5000 benign component rows plus all eligible USD transfers incident to 20 bounded positive-anchor endpoint neighborhoods.',
              'limitations': ['Label-stratified challenge sample; prevalence is deliberately altered.',
                              'Anchor account neighborhoods are complete within eligible USD graph, but full laundering schemes and boundary-account neighborhoods may be incomplete.',
                              'Labels are offline only. This does not establish fraud-detection accuracy.'],
              'original_source_lines_in_subset_order': lines, 'anchor_source_lines': anchors}
    (out / 'selection.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if 'lines' not in k}, indent=2))


if __name__ == '__main__':
    main()
