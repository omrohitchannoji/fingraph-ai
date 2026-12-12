# Recovering the hackathon baseline

The verified archive `backups/hackathon-baseline-20261211.zip` contains the original source and artifacts, including the historical database. SHA256:

`a5d1a1631b6283371f34dfec8a61d8d6c863b17fb6e83b46b913abbb6e3d2543`

To inspect or recover it, extract it into a **new empty directory**, then compare files. Do not extract over the current application or replace its PostgreSQL data. The archive excludes generated Python caches and temporary files. It is ignored by Git because it contains historical data and is a local recovery artifact.

Supported runtime paths:

- `app/`: new backend; `web/`: React frontend.
- `fixtures/`: synthetic input; `evaluation/`: labels, evaluator and results.
- PostgreSQL Docker volume `postgres_data`: canonical records and investigation history.
- `runtime/index/` or mounted runtime volume: rebuildable FAISS caches.
- `tests/`: isolated checks; PostgreSQL tests create and remove a unique test schema.
- Root Python files, `backend/`, `frontend/`, and old notebooks: historical implementation, not supported entry points.
