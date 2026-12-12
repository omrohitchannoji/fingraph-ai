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


def test_network_selection_preserves_components_and_ignores_labels(tmp_path):
    from scripts.select_ibm_networks import select
    source = tmp_path / 'network.csv'
    with source.open('w', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(HEADER)
        # A four-transfer component cannot fit; the three-transfer component can.
        for group, size in [('large', 4), ('small', 3)]:
            for index in range(size):
                writer.writerow(['2022/09/01 00:20', '1', group + str(index), '1',
                                 group + str(index + 1), '10', 'US Dollar', '10',
                                 'US Dollar', 'ACH', '0'])
    result = select(source, tmp_path / 'selection', source.stat().st_size, 3)
    assert result['selected_rows'] == 3
    assert result['component_sizes'] == [3]
    assert result['original_source_lines_in_subset_order'] == [6, 7, 8]
    changed = source.read_text().replace(',0\n', ',1\n')
    source.write_text(changed)
    other = select(source, tmp_path / 'other-selection', source.stat().st_size, 3)
    assert other['original_source_lines_in_subset_order'] == result['original_source_lines_in_subset_order']
    with pytest.raises(ValueError, match='size'):
        select(source, tmp_path / 'bad', 1, 3)
