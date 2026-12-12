# Synthetic data and interpretation

`fixtures/development.json` has 22 fixed transactions. It contains a three-transfer cycle, three near-threshold payments, fan-in/fan-out, a two-hop path, salary/purchase transactions, and payments separated by several days. All accounts, memos, amounts, and timestamps are synthetic.

`fixtures/evaluation.json` uses different identifiers and timestamps but currently shares the development scenario templates. This is a repeatability check, **not an independent generalization benchmark**. Two labeled retrieval questions are insufficient to substantiate broad retrieval-quality claims. More independently designed cases are required before reporting portfolio performance.

The legitimate merchant collection example deliberately satisfies the fan-in rule. It demonstrates why graph topology does not establish fraud. Pattern precision/recall in the initial evaluator measures rule matching, not fraud classification.

Labels live in `evaluation/*_labels.json`; ingestion, enrichment and indexing do not load them. USD threshold rules are illustrative configurations rather than interpretations of reporting laws. All sums are in one currency; cycles report gross transfer volume, not unique principal.

The original `financial_graph.db` is a historical artifact and is not read by the supported application. PostgreSQL records preserve source, batch, schema version and event time.
