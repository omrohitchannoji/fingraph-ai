from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Transaction(StrictModel):
    txn_id: str = Field(min_length=1, max_length=80, pattern=r'^[A-Za-z0-9_-]+$')
    from_id: str = Field(min_length=1, max_length=80, pattern=r'^[A-Za-z0-9_-]+$')
    to_id: str = Field(min_length=1, max_length=80, pattern=r'^[A-Za-z0-9_-]+$')
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2, allow_inf_nan=False)
    currency: str = Field(default='USD', pattern=r'^[A-Z]{3}$')
    timestamp: datetime
    memo: str = Field(default='', max_length=2000)
    device_id: str | None = Field(default=None, max_length=100)
    ip_address: str | None = Field(default=None, max_length=64)
    source: str = Field(min_length=1, max_length=100)
    batch: str = Field(min_length=1, max_length=100)
    schema_version: Literal[1] = 1

    @field_validator('timestamp')
    @classmethod
    def aware(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError('timestamp must include a timezone')
        return value.astimezone(timezone.utc)

    @field_validator('ip_address')
    @classmethod
    def valid_ip(cls, value):
        if value:
            import ipaddress
            return str(ipaddress.ip_address(value))
        return None


class SearchArgs(StrictModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=8, ge=1, le=20)
    hops: int = Field(default=2, ge=0, le=3)
    scope: Literal['auto', 'direct', 'network'] = Field(default='auto', description='direct limits evidence to transfers incident to named accounts; network allows neighboring evidence.')
    account_ids: list[str] = Field(default_factory=list, max_length=12, description='Explicit account identifiers from the question; unknown identifiers return no evidence. Use for names not recognizable as IDs in text.')


class NeighborsArgs(StrictModel):
    account: str = Field(min_length=1, max_length=80)
    hops: int = Field(default=1, ge=1, le=3)


class PathArgs(StrictModel):
    source: str = Field(min_length=1, max_length=80)
    target: str = Field(min_length=1, max_length=80)
    max_hops: int = Field(default=4, ge=1, le=5)
    window_hours: int = Field(default=24, ge=1, le=168)


class ScanArgs(StrictModel):
    pattern: Literal['all', 'structuring', 'fan_in', 'fan_out', 'circular'] = 'all'
    account: str | None = Field(default=None, max_length=80)
    window_hours: int = Field(default=24, ge=1, le=168)


class FinishArgs(StrictModel):
    transaction_ids: list[str] = Field(default_factory=list, max_length=30)
    alert_ids: list[str] = Field(default_factory=list, max_length=20)
    path_ids: list[str] = Field(default_factory=list, max_length=10)
    status: Literal['evidence_found', 'insufficient_evidence']


class InvestigationRequest(StrictModel):
    query: str = Field(min_length=3, max_length=1000)
    mode: Literal['agent', 'explore'] = 'agent'


class Entity(StrictModel):
    text: str = Field(min_length=1, max_length=200)
    label: Literal['PERSON', 'ORG', 'GPE', 'LOC']
    start: int = Field(ge=0)
    end: int = Field(gt=0)
