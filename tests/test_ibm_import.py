import csv
import json
import pytest
from scripts.prepare_ibm_aml import HEADER, prepare


def test_bank_identity_labels_and_exclusions(tmp_path):
    source = tmp_path / 'example.csv'
    base = ['2022/09/01 00:20', '010', '123', '011', '123', '10.25', 'US Dollar', '10.25', 'US Dollar', 'ACH', '1']
    with source.open('w', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(HEADER)
        writer.writerow(base)
        writer.writerow(base[:6] + ['Euro'] + base[7:])
    output = tmp_path / 'prepared'
    manifest = prepare(source, output, 5, True)
    rows = json.loads((output / 'transactions.json').read_text())
    labels = json.loads((output / 'evaluation_labels.json').read_text())
    assert rows[0]['from_id'] != rows[0]['to_id']
    assert 'laundering' not in json.dumps(rows).lower()
    assert labels[rows[0]['txn_id']]['is_laundering'] == 1
    assert manifest['excluded'] == {'non_usd_or_fx': 1}
    assert rows[0]['device_id'] is None and rows[0]['ip_address'] is None
    with pytest.raises(FileExistsError):
        prepare(source, output, 5, True)
    with pytest.raises(ValueError, match='assume-utc'):
        prepare(source, tmp_path / 'other', 5, False)
