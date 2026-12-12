from collections import deque
from datetime import timedelta
import networkx as nx
from app.db import fingerprint


class Graph:
    def __init__(self, records, enrichments=None):
        self.records = {r.txn_id: r for r in records}
        self.g = nx.MultiDiGraph()
        for r in sorted(records, key=lambda x: (x.timestamp, x.txn_id)):
            for account in (r.from_id, r.to_id):
                self.g.add_node('account:' + account, kind='account', label=account)
            self.g.add_edge('account:' + r.from_id, 'account:' + r.to_id, key=r.txn_id, kind='transfer', txn_id=r.txn_id)
            for kind, value in [('device', r.device_id), ('ip', r.ip_address)]:
                if value:
                    self.g.add_node(kind + ':' + value, kind=kind, label=value)
                    self.g.add_edge('account:' + r.from_id, kind + ':' + value, key=r.txn_id, kind='association', txn_id=r.txn_id)
            for entity in (enrichments or {}).get(r.txn_id, {}).get('entities', []):
                key = 'mention:' + entity['label'] + ':' + entity['normalized']
                self.g.add_node(key, kind='unverified_mention', label=entity['text'])
                self.g.add_edge('account:' + r.from_id, key, key=r.txn_id, kind='memo_mention', txn_id=r.txn_id)
        self.version = fingerprint([r.model_dump(mode='json') for r in sorted(records, key=lambda r: r.txn_id)])

    def account(self, ident):
        if 'account:' + ident not in self.g:
            raise ValueError(f'Unknown account: {ident}')

    def neighbors(self, account, hops=1, limit=100):
        self.account(account)
        distances = nx.single_source_shortest_path_length(self.g.to_undirected(as_view=True), 'account:' + account, cutoff=hops)
        ids = sorted({d['txn_id'] for u, v, d in self.g.edges(data=True) if u in distances and v in distances})
        return {'transaction_ids': ids[:limit], 'truncated': len(ids) > limit, 'account': account, 'hops': hops}

    def paths(self, source, target, max_hops=4, window_hours=24, max_states=5000):
        self.account(source); self.account(target)
        queue = deque([(source, [], {source}, None, None, None)])
        results = []; states = 0; examined_edges = 0; capped = False
        while queue and states < max_states and len(results) < 20:
            node, path, seen, first, last, currency = queue.popleft(); states += 1
            if len(path) >= max_hops:
                continue
            for _, v, d in self.g.out_edges('account:' + node, data=True):
                examined_edges += 1
                if examined_edges > max_states * 10:
                    capped = True; queue.clear(); break
                if d['kind'] != 'transfer':
                    continue
                r = self.records[d['txn_id']]
                if last and (r.timestamp < last or r.timestamp - first > timedelta(hours=window_hours) or r.currency != currency):
                    continue
                new = path + [r.txn_id]
                if r.to_id == target:
                    results.append({'id': 'path-' + fingerprint(new)[:12], 'transaction_ids': new, 'source': source, 'target': target, 'hops': len(new), 'currency': r.currency, 'temporal': True})
                    if len(results) >= 20:
                        capped = True
                        break
                elif r.to_id not in seen:
                    if len(queue) < max_states:
                        queue.append((r.to_id, new, seen | {r.to_id}, first or r.timestamp, r.timestamp, r.currency))
                    else:
                        capped = True
        return {'paths': results, 'truncated': bool(queue) or capped, 'states_examined': states}

    def export(self, ids=None, limit=300):
        wanted = set(ids) if ids is not None else set(self.records)
        selected = sorted(wanted & self.records.keys())[:limit]
        nodes = {}; edges = []
        for ident in selected:
            r = self.records[ident]
            for acct in (r.from_id, r.to_id):
                nodes[acct] = {'data': {'id': acct, 'label': acct}}
            edges.append({'data': {'id': 'transfer:' + r.txn_id, 'txn_id': r.txn_id, 'source': r.from_id, 'target': r.to_id, 'label': f'{r.currency} {r.amount}'}})
        return {'nodes': list(nodes.values()), 'edges': edges, 'truncated': len(wanted) > limit, 'version': self.version}
