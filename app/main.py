import secrets
import logging
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
from app.config import settings
from app.db import Ledger
from app.schema import Transaction, InvestigationRequest, ScanArgs
from app.service import Service, ProjectionUnavailable
from app.detectors import scan

config = settings()
service = Service(Ledger(config.database_url), config)


@asynccontextmanager
async def lifespan(application):
    # Liveness remains available when external dependencies fail; readiness reports the failure.
    try:
        service.refresh()
    except Exception as exc:
        logging.getLogger(__name__).warning('Initial projection unavailable (%s)', type(exc).__name__)
    yield
    service.ledger.engine.dispose()


app = FastAPI(title='FinGraph AI / Agentic GraphRAG', lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=config.cors_origins, allow_methods=['GET', 'POST'], allow_headers=['Content-Type', 'Authorization'])
rate_lock = threading.Lock(); calls = defaultdict(deque)
agent_slot = threading.BoundedSemaphore(1)


@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=503, content={'detail': 'PostgreSQL is unavailable or migrations have not run.'})


@app.exception_handler(ProjectionUnavailable)
async def projection_error(request, exc):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=503, content={'detail': 'Transaction evidence is temporarily unavailable. Try again later.'})


def admin(authorization: str = Header(default='')):
    if not config.admin_token or not secrets.compare_digest(authorization.encode('utf-8'), ('Bearer ' + config.admin_token).encode('utf-8')):
        raise HTTPException(401, 'Administrator token required')


def limit(request: Request):
    # Single-process demo limiter. Deployment runs one worker; proxy does not trust client XFF.
    now = time.monotonic(); host = request.client.host if request.client else 'unknown'
    with rate_lock:
        for key in list(calls):
            while calls[key] and now - calls[key][0] > 3600:
                calls[key].popleft()
            if not calls[key]:
                del calls[key]
        if len(calls[host]) >= 20 or sum(len(v) for v in calls.values()) >= 100:
            raise HTTPException(429, 'Demo request allowance reached. Try again later.')
        calls[host].append(now)


@app.get('/api/health')
def health():
    return {'status': 'alive'}


@app.get('/api/status')
def status():
    try:
        graph, retriever = service.snapshot()
    except Exception:
        raise HTTPException(503, 'Database or graph/index projection unavailable. Check backend logs and configuration.')
    return {'database': 'postgresql', 'transactions': len(graph.records), 'graph_nodes': graph.g.number_of_nodes(), 'snapshot': graph.version, 'retrieval': retriever.status, 'retrieval_warning': retriever.error, 'extraction': service.enricher.status, 'agent': 'configured_not_verified' if config.bedrock_model_id else 'not_configured', 'dataset': 'synthetic' if config.demo_mode else 'configured_source', 'stream': 'manual/replay ingestion; no external listener running'}


@app.get('/api/graph')
def graph():
    graph, _ = service.snapshot()
    return graph.export()


@app.get('/api/transactions')
def transactions():
    graph, _ = service.snapshot()
    return [r.model_dump(mode='json') for r in list(graph.records.values())[:300]]


@app.post('/api/ingest', dependencies=[Depends(admin)])
def ingest(records: list[Transaction]):
    if not 1 <= len(records) <= 500:
        raise HTTPException(422, 'Provide 1-500 transactions')
    try:
        return service.ingest(records)
    except ValueError as exc:
        raise HTTPException(409, str(exc))


@app.post('/api/scan', dependencies=[Depends(limit)])
def risk_scan(args: ScanArgs):
    graph, _ = service.snapshot()
    try:
        return scan(graph, **args.model_dump())
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@app.post('/api/investigate', dependencies=[Depends(limit)])
def investigate(req: InvestigationRequest):
    if not agent_slot.acquire(blocking=False):
        raise HTTPException(429, 'Another investigation is running; try again shortly.')
    try:
        return service.investigate(req.query, req.mode)
    finally:
        agent_slot.release()


@app.get('/api/history', dependencies=[Depends(admin)])
def history():
    return service.ledger.history()


@app.get('/api/history/{ident}', dependencies=[Depends(admin)])
def history_item(ident: str):
    result = service.ledger.investigation(ident)
    if result is None:
        raise HTTPException(404, 'Investigation not found')
    return result
