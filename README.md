# FinGraph AI - Agentic GraphRAG

A financial investigation portfolio application using React, FastAPI, PostgreSQL, NetworkX, Sentence Transformers/FAISS, spaCy and Amazon Bedrock. Originally developed for a CDAC hackathon, where the user reports a first-place finish. The new implementation is in progress; see PROJECT_PLAN.md for verified milestones and outstanding work.

## Current verification

- PostgreSQL migrations, deterministic ingestion, duplicate/conflict handling and persistence were exercised locally.
- Temporal graph paths, windowed pattern checks, hybrid retrieval and simulated tool-use orchestration have regression tests.
- React TypeScript/Vite build passed; the local dashboard displayed API evidence in browser testing.
- Live Bedrock inference and AWS deployment have **not** been verified. Model availability is shown separately from code support.
- Evaluation includes a 40-question IBM synthetic calibration benchmark with preserved before/after results. It does not establish real-world fraud accuracy. See evaluation/IBM_BENCHMARK.md.
- API/core/import regression suite: 26 checks passed, including safe dependency-failure responses, protected-input validation and investigation-slot recovery using injected dependencies. Live Bedrock and cloud setup are deferred.

## Architecture

Transactions -> validated PostgreSQL ledger -> NetworkX snapshot and persisted FAISS index -> hybrid evidence retrieval and risk tools -> bounded Bedrock tool loop -> source-derived findings in React.

PostgreSQL is the source of truth. NetworkX and FAISS can be rebuilt. One API worker owns the in-memory projections. The agent selects observed evidence IDs; displayed factual fields come from source records. This prevents invented transaction fields, but model-selected relevance still requires review. Explore mode retrieves evidence without an LLM and is labeled accordingly.

## Local setup (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
# Create .env from .env.example only if .env does not already exist.
# Set a generated POSTGRES_PASSWORD and ADMIN_TOKEN; never commit them.
# Host DATABASE_URL uses localhost:55432 for the Compose database.
# If Windows reserves that port, set POSTGRES_HOST_PORT=15432 in .env
# and use localhost:15432 in DATABASE_URL before starting the API.
docker compose up -d postgres
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m scripts.seed
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers
```

In a second terminal:

```powershell
cd web
npm ci
npm run dev
```

Open http://localhost:5173. Choose **Explore evidence (no LLM)** while Bedrock is unconfigured. API docs are at http://localhost:8000/docs. API administrator operations require `Authorization: Bearer <ADMIN_TOKEN>`; do not put this token in frontend source or localStorage.

Alternatively run `docker compose up --build -d`, then `docker compose exec api python -m scripts.seed`. The Docker UI is http://localhost:8080. The basic image uses lexical search; the complete semantic image requires `INSTALL_ML=true` at build time and `EMBEDDING_MODE=semantic` at runtime.

## Semantic models and cloud agent

```powershell
.\.venv\Scripts\python -m pip install -r requirements-ml.txt
.\.venv\Scripts\python -m scripts.download_models
```

Set EMBEDDING_MODE=semantic and restart. Missing models produce a visible lexical fallback, never a fake semantic success. Set AWS_REGION and BEDROCK_MODEL_ID to an accessible tool-capable model, using AWS profiles locally or an IAM role on EC2. The application does not invent a default model or silently replace an unavailable cloud agent. BEDROCK_ENRICHMENT is a separate opt-in that incurs memo-extraction calls.

## Demonstration questions

1. Check whether D-A participates in a circular transaction path.
2. Inspect D-S for near-threshold transfers within 24 hours.
3. Trace the time-ordered path from D-START to D-END.
4. Find fan-in patterns involving D-HUB within 24 hours.
5. Find fan-out patterns from D-DIST within 24 hours.

The full agent mode needs Bedrock access. Fixed records are in fixtures/development.json; expected labels are outside the indexed data. Risk signals are heuristics and do not prove intent or legal violations. A legitimate merchant example intentionally triggers fan-in.

## Tests and evaluation

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m evaluation.run
cd web
npm run build
```

TEST_DATABASE_URL enables the PostgreSQL test, which creates and removes a uniquely named test schema. Use a disposable test database. The evaluator currently has only two retrieval questions and related scenario templates across splits. See docs/DATA.md for limits.

## Project layout

- app/: supported backend; web/: supported React frontend.
- migrations/: Alembic schema; fixtures/: synthetic records.
- tests/: current tests; evaluation/: labels and results.
- deploy/: prepared AWS Compose/gateway configuration; docs/AWS_DEPLOYMENT.md: deployment prerequisites and runbook.
- PROJECT_PLAN.md: maintained checklist and progress log.

Root Python modules, backend/, frontend/, old notebooks and financial_graph.db are historical hackathon artifacts. They are not used by the new runtime. A recovery archive and instructions are described in docs/BASELINE.md. Do not run the historical test_pipeline.py against current work.

## Outstanding work

Live model-enabled integration, independent evaluation expansion, cloud model selection/access, AWS infrastructure and public deployment are tracked in PROJECT_PLAN.md. The AWS runbook is preparation, not evidence of an existing deployment. Do not call the application production-grade.
