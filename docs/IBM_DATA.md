# IBM AML data preparation

## Scenario selection

Run `python -m scripts.select_ibm_scenarios` after connected selection. It checks the full
source checksum and adds eligible-USD incident transactions around 20 positive anchor
transfers, choosing bounded neighborhoods to stay under capacity. Output:
`runtime/aml/scenarios/` (5792 rows, 21 positive labels). Labels guide this challenge-set
selection but remain in a separate offline file, never canonical transaction text.
This is deliberately label-stratified and cannot estimate population prevalence; incident
neighborhoods do not guarantee complete laundering schemes. All original line mappings
are retained. No raw rows or labels are committed.

Source: https://github.com/IBM/AML-Data links to the publisher's Kaggle dataset:
https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml

IBM describes this as entirely synthetic virtual-world data, not anonymized real customers.
The repository code license is Apache-2.0; the **data** license is CDLA-Sharing-1.0:
https://spdx.org/licenses/CDLA-Sharing-1.0.html
Raw and prepared datasets stay under ignored `runtime/aml/`; this checkpoint does not redistribute them.

## Prepare a local sample

Download `HI-Small_Trans.csv` from the publisher. The public file listing currently reports
475664283 bytes. Verify download completion before preparing data.

```powershell
.\.venv\Scripts\python -m scripts.prepare_ibm_aml runtime/aml/HI-Small_Trans.csv runtime/aml/prepared --limit 5000 --assume-utc
```

The output directory must not already exist. The script produces:

- `transactions.json`: validated canonical records, no target labels.
- `evaluation_labels.json`: laundering labels and source line numbers, for offline evaluation only.
- `manifest.json`: source SHA256, selection, exclusions, license and mapping assumptions.

Duplicate `Account` headers are read positionally. Account identities incorporate both bank
and account values. Transaction IDs include file digest and row number, preserving identical
looking transfers as distinct events. Only positive same-amount USD transfers are selected;
FX and unequal received/paid amounts need a richer schema before import. Timezones are absent
from source rows; `--assume-utc` explicitly acknowledges an interpretation, not a verified source zone.
Memo text contains only the source payment format. Devices and IPs remain absent.

## Acceptance boundary and remaining work

### Completed source and connected sample, 13 December 2026

Full local source: `runtime/aml/HI-Small-complete.csv`, 475664283 bytes and 5078345 rows.
SHA256: `b19d39f515523373f991b689c07e11e7b0b95c17a2c27a87d91584ae16c5b040`.
The download was assembled from byte ranges whose response ranges and lengths were checked.
Its size matches the publisher listing; the hash is a local provenance record.

The selector scanned 1856392 eligible USD rows and produced 5000 transfers in 187
complete components of that filtered graph, under `runtime/aml/connected/`.
All 5000 canonical records validate and have unique IDs. None contains a target-label field.
Offline labels show **zero laundering-positive records** in this selection. This is suitable
as benign/false-positive evaluation material only; it cannot measure laundering recall.
Select additional labeled scenarios from the larger networks before freezing a benchmark.
No PostgreSQL load has been performed. The earlier prefix acquisition below is historical.

## Select connected groups from the complete source

```powershell
.\.venv\Scripts\python -m scripts.select_ibm_networks runtime/aml/HI-Small-complete.csv runtime/aml/connected --expected-bytes 475664283 --limit 5000
```

The selector rejects incomplete files by byte size, scans all rows, and selects whole
weakly connected components in the eligible USD graph, largest first within the budget.
Components smaller than three transfers and those too large to fit are omitted.
Selection never consults target labels. It writes selected source CSV, original source
line mapping, full-file SHA256 and prepared transactions/labels in separate files.
The SHA256 records local provenance; no publisher checksum is available here for comparison.
Completeness applies only after currency/amount filtering, not to the original all-currency network.
This sampling favors smaller disconnected networks and is not representative of overall prevalence.

### Acquisition checkpoint, 13 December 2026

The full 475664283-byte download did not complete during this checkpoint. A prefix of
30000 complete CSV data rows was extracted from the partial public download into
`runtime/aml/HI-Small-prefix.csv`. Its SHA256 is
`320ba38bca406123472475bf743c075a9b76e470216deb1129f09eeaf38035e6`.
This checksum identifies the local prefix, **not the complete publisher file**.
Preparing this prefix selected 5000 records from 5005 examined rows (5 non-USD/FX exclusions).
Artifacts reside in `runtime/aml/prepared/`. Partial downloads are not complete datasets.
Finish acquisition and verify the publisher file size before selecting a final benchmark.

This prefix sample validates data preparation. It is not a complete connected network, a
representative prevalence sample, or a frozen evaluation set. No automatic PostgreSQL load occurs.
Review and select complete scenarios next, then load through the supported ingestion path.
Never index the labels or pattern answer files. Keep the existing tiny fixtures for regression checks.
Create reviewed question-specific evidence labels before evaluating retrieval or a live agent.
Laundering labels alone do not define correct answers to investigation questions.
