"""PostgreSQL canonical ledger. Derived graph/index state is rebuildable."""
import hashlib
import json
from datetime import datetime, timezone
from sqlalchemy import DateTime, String, create_engine, select, text
from sqlalchemy.dialects.postgresql import JSONB, insert
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from app.schema import Transaction


class Base(DeclarativeBase):
    pass


class TransactionRow(Base):
    __tablename__ = 'transactions_v2'
    txn_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    fingerprint: Mapped[str] = mapped_column(String(64))
    record: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class InvestigationRow(Base):
    __tablename__ = 'investigations'
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    payload: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class EnrichmentRow(Base):
    __tablename__ = 'enrichments'
    txn_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    payload: Mapped[dict] = mapped_column(JSONB)


def fingerprint(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


class Ledger:
    def __init__(self, url):
        if not url.startswith('postgresql+psycopg://'):
            raise ValueError('PostgreSQL required')
        self.engine = create_engine(url, pool_pre_ping=True, connect_args={'connect_timeout': 5})

    def ping(self):
        with self.engine.connect() as c:
            c.execute(text('SELECT 1 FROM transactions_v2 LIMIT 1'))

    def ingest(self, records: list[Transaction]):
        inserted = 0
        with Session(self.engine) as session, session.begin():
            for item in records:
                payload = item.model_dump(mode='json')
                digest = fingerprint(payload)
                result = session.execute(insert(TransactionRow).values(txn_id=item.txn_id, fingerprint=digest, record=payload).on_conflict_do_nothing().returning(TransactionRow.txn_id)).scalar_one_or_none()
                if result:
                    inserted += 1
                else:
                    old = session.get(TransactionRow, item.txn_id)
                    if old.fingerprint != digest:
                        raise ValueError(f'Conflicting transaction ID: {item.txn_id}')
        return {'inserted': inserted, 'duplicates': len(records) - inserted}

    def records(self, limit=10000):
        with Session(self.engine) as session:
            rows = session.scalars(select(TransactionRow.record).order_by(TransactionRow.txn_id).limit(limit + 1)).all()
        if len(rows) > limit:
            raise ValueError('Dataset exceeds configured snapshot limit; increase capacity explicitly')
        return [Transaction.model_validate(r) for r in rows]

    def save_enrichment(self, txn_id, payload):
        with Session(self.engine) as session, session.begin():
            session.execute(insert(EnrichmentRow).values(txn_id=txn_id, payload=payload).on_conflict_do_update(index_elements=['txn_id'], set_={'payload': payload}))

    def save_investigation(self, payload):
        with Session(self.engine) as session, session.begin():
            session.add(InvestigationRow(id=payload['id'], payload=payload))

    def history(self):
        with Session(self.engine) as session:
            rows = session.execute(select(InvestigationRow.id, InvestigationRow.created_at).order_by(InvestigationRow.created_at.desc()).limit(50)).all()
        return [{'id': r.id, 'created_at': r.created_at.isoformat()} for r in rows]

    def investigation(self, ident):
        with Session(self.engine) as session:
            row = session.get(InvestigationRow, ident)
            return row.payload if row else None
