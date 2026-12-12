"""Windowed pattern signals, not legal determinations or fraud probabilities."""
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal
from app.db import fingerprint


def scan(graph, pattern='all', account=None, window_hours=24):
    if account:
        graph.account(account)
    groups = defaultdict(list)
    for r in graph.records.values():
        groups[(r.from_id, r.currency, 'out')].append(r)
        groups[(r.to_id, r.currency, 'in')].append(r)
    alerts = []; seen = set(); truncated = False

    def emit(kind, primary, rows):
        ids = [r.txn_id for r in sorted(rows, key=lambda r: (r.timestamp, r.txn_id))]
        signature = (kind, tuple(sorted(ids)))
        if signature in seen:
            return
        seen.add(signature)
        alerts.append({'id': 'alert-' + fingerprint([kind, sorted(ids)])[:12], 'pattern': kind, 'account': primary, 'currency': rows[0].currency, 'amount': str(sum((r.amount for r in rows), Decimal('0'))), 'transaction_ids': ids, 'window_hours': window_hours, 'first_timestamp': min(r.timestamp for r in rows).isoformat(), 'last_timestamp': max(r.timestamp for r in rows).isoformat(), 'severity': 'review', 'interpretation': 'Pattern match requiring human review; not proof of fraud.'})

    for (primary, currency, direction), records in sorted(groups.items()):
        if account and primary != account:
            continue
        records.sort(key=lambda r: (r.timestamp, r.txn_id))
        emitted_sets = set()
        for i, first in enumerate(records):
            window = [r for r in records[i:] if r.timestamp - first.timestamp <= timedelta(hours=window_hours)]
            if direction == 'out' and pattern in ('all', 'structuring') and currency == 'USD':
                near = [r for r in window if Decimal('8000') <= r.amount < Decimal('10000')]
                if len(near) >= 3:
                    emit('structuring', primary, near)
            kind = 'fan_out' if direction == 'out' else 'fan_in'
            counterparties = {r.to_id if direction == 'out' else r.from_id for r in window}
            if pattern in ('all', kind) and len(counterparties) >= 3:
                key = (kind, tuple(sorted(r.txn_id for r in window)))
                if key not in emitted_sets:
                    emit(kind, primary, window); emitted_sets.add(key)
    if pattern in ('all', 'circular'):
        accounts = [account] if account else sorted({r.from_id for r in graph.records.values()})
        # Global cap prevents a large account count from multiplying unbounded DFS work.
        budget = 10000
        for primary in accounts:
            if budget <= 0:
                truncated = True; break
            result = graph.paths(primary, primary, max_hops=5, window_hours=window_hours, max_states=min(1000, budget))
            budget -= result['states_examined']; truncated |= result['truncated']
            for path in result['paths']:
                rows = [graph.records[i] for i in path['transaction_ids']]
                if len(rows) >= 2 and min(r.amount for r in rows) / max(r.amount for r in rows) >= Decimal('0.8'):
                    emit('circular', primary, rows)
    alerts.sort(key=lambda a: (a['pattern'], a['account'], a['id']))
    return {'alerts': alerts[:100], 'truncated': truncated or len(alerts) > 100, 'rules': {'structuring': 'USD 8000 <= amount < 10000; at least 3 within window', 'fan_in_out': 'at least 3 distinct counterparties, same currency within window', 'circular': '2-5 time-ordered transfers, same currency, min/max amount >= 0.8; gross transfer sum is not unique capital'}, 'window_hours': window_hours}
