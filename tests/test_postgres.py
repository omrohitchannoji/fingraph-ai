"""Uses a disposable PostgreSQL schema; never drops the application's tables."""
import json
import os
import uuid
from pathlib import Path
import pytest
from sqlalchemy import create_engine, text
from app.db import Ledger, Base
from app.schema import Transaction


@pytest.mark.integration
def test_idempotency_conflict_and_restart():
    url=os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('Set TEST_DATABASE_URL to a disposable PostgreSQL database')
    schema='test_'+uuid.uuid4().hex
    engine=create_engine(url)
    with engine.begin() as c:
        c.execute(text(f'CREATE SCHEMA {schema}'))
    ledger=Ledger(url)
    ledger.engine.dispose()
    ledger.engine=create_engine(url, connect_args={'options':f'-csearch_path={schema}'})
    try:
        Base.metadata.create_all(ledger.engine)
        records=[Transaction.model_validate(r) for r in json.loads(Path('fixtures/development.json').read_text())]
        assert ledger.ingest(records)['inserted']==len(records)
        assert ledger.ingest(records)['duplicates']==len(records)
        with pytest.raises(ValueError):
            ledger.ingest([records[0].model_copy(update={'memo':'conflicting'})])
        assert ledger.records()[0].memo != 'conflicting'
        ledger.engine.dispose()
        assert len(ledger.records())==len(records)
    finally:
        ledger.engine.dispose()
        with engine.begin() as c:
            c.execute(text(f'DROP SCHEMA {schema} CASCADE'))
        engine.dispose()
