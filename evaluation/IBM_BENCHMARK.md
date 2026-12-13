# Initial IBM evidence benchmark

## Reproduce

After IBM scenario preparation:

```powershell
python -m scripts.load_ibm_scenarios
python -m evaluation.ibm_questions --mode lexical
python -m evaluation.ibm_questions --mode semantic
```

The loader uses local DATABASE_URL and retains existing records. It checks capacity,
replay idempotency and persistence after reconnect. The benchmark evaluates only the 5792
prepared IBM records, excluding the 22 demo rows also retained in PostgreSQL. It builds an
in-memory graph/index through application classes; it does not call HTTP or Bedrock.
Semantic mode must load successfully; fallback results are rejected.

The 40 cases are generated deterministically from source fields before retrieval:
30 accounts with 2-5 incident transfers, 5 endpoint pairs with a known valid two-hop
time-ordered USD path within 24 hours, and 5 account IDs verified absent from the source.
Gold path evidence is one valid path, not an exhaustive listing. Gold IDs do not come
from retrieval output. The local question file is frozen and refuses changes on rerun.
Questions and transaction rows stay under ignored runtime/aml; committed results contain
aggregate/per-case counts and provenance hashes, with no underlying data redistribution.

## Results — 13 December 2026

| Metric | Lexical hybrid | Semantic hybrid |
| --- | --- | --- |
| Expected-evidence recall at 20 (35 nonempty cases) | 1.0 | 1.0 |
| Mean direct-account precision at 20 (30 cases) | 0.142378 | 0.142378 |
| Empty retrieval on nonexistent accounts | 5/5 | 0/5 |
| Gold paths found by graph tool | 5/5 | 5/5 |

Graph expansion overreturns for direct-account questions. Semantic nearest-neighbor search
returns unrelated evidence for unknown accounts. These failures are recorded without tuning
in this checkpoint. Fix them next and preserve this baseline. Agent abstention is untested.

## Limits

These are template-generated calibration cases, reviewed at the selection/gold-rule level,
not an independently human-reviewed question set. There are no claim-quality, pattern-classifier,
live-agent or real-world accuracy claims. Label-stratified neighborhoods and small benign
components do not preserve population prevalence. Missing original narratives limit semantic
interpretation tests. Add held-out scenarios and varied human-authored questions before
reporting generalization or portfolio accuracy.
