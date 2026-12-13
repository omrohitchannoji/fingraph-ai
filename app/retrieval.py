import json
import re
import os
from pathlib import Path
import numpy as np
from app.db import fingerprint


def tokens(text):
    return set(re.findall(r'[\w-]+', text.casefold()))


class Retriever:
    def __init__(self, graph, config, enrichments=None):
        self.graph = graph; self.config = config
        self.ids = sorted(graph.records)
        self.texts = []
        for i in self.ids:
            r = graph.records[i]
            entities = (enrichments or {}).get(i, {}).get('entities', [])
            self.texts.append(f'{r.from_id} transferred {r.currency} {r.amount} to {r.to_id} on {r.timestamp.isoformat()}. {r.memo} ' + ' '.join(e['text'] for e in entities))
        self.model = None; self.index = None; self.status = 'lexical'
        self.error = None
        if config.embedding_mode == 'semantic':
            try:
                import faiss
                from sentence_transformers import SentenceTransformer
                self.model = SentenceTransformer(config.embedding_model, local_files_only=True)
                dimension = self.model.get_sentence_embedding_dimension()
                version = fingerprint([graph.version, config.embedding_model, self.texts, dimension, 'v1'])
                directory = Path(config.index_dir); directory.mkdir(parents=True, exist_ok=True)
                path = directory / f'{version}.faiss'
                mapping = directory / f'{version}.json'
                if path.exists() and mapping.exists() and json.loads(mapping.read_text()) == self.ids:
                    self.index = faiss.read_index(str(path))
                    if self.index.ntotal != len(self.ids) or self.index.d != dimension:
                        raise ValueError('Index metadata does not match data')
                else:
                    self.index = faiss.IndexFlatIP(dimension)
                    if self.texts:
                        vectors = self.model.encode(self.texts, normalize_embeddings=True, convert_to_numpy=True).astype('float32')
                        self.index.add(vectors)
                    temporary = str(path) + '.tmp'
                    faiss.write_index(self.index, temporary); os.replace(temporary, path)
                    mapping.write_text(json.dumps(self.ids), encoding='utf-8')
                self.status = 'semantic_faiss'
            except Exception as exc:
                self.model = None; self.index = None
                self.status = 'lexical_fallback'
                self.error = f'Semantic model/index unavailable ({type(exc).__name__}); lexical search is active.'

    def vector_search(self, query, top_k=8):
        if not self.ids:
            return []
        if self.index is not None:
            vector = self.model.encode([query], normalize_embeddings=True, convert_to_numpy=True).astype('float32')
            scores, indices = self.index.search(vector, min(top_k, len(self.ids)))
            return [{'txn_id': self.ids[i], 'score': float(s), 'source': 'semantic'} for i, s in zip(indices[0], scores[0]) if i >= 0]
        query_tokens = tokens(query)
        results = [(len(query_tokens & tokens(t)) / max(1, len(query_tokens)), i) for i, t in enumerate(self.texts)]
        results.sort(key=lambda pair: (-pair[0], self.ids[pair[1]]))
        return [{'txn_id': self.ids[i], 'score': s, 'source': 'lexical'} for s, i in results[:top_k] if s > 0]

    def hybrid(self, query, top_k=8, hops=2, scope='auto', account_ids=None):
        accounts = sorted({r.from_id for r in self.graph.records.values()} | {r.to_id for r in self.graph.records.values()})
        known = {a.casefold(): a for a in accounts}
        prefixes = {a.split('-')[0].casefold() for a in accounts if '-' in a}
        # Conservative ID recognition; free-text account names should use account_ids.
        candidates = set(account_ids or [])
        transaction_ids = {i.casefold() for i in self.graph.records}
        for value in re.findall(r'(?<!\w)[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)+(?!\w)', query):
            if value.casefold() in transaction_ids and value.casefold() not in known:
                continue
            if re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
                continue
            if (value.split('-')[0].casefold() in prefixes or
                    'account' in re.split('[-_]', value.casefold()) or
                    (re.search('[A-Za-z]', value) and re.search(r'\d', value))):
                candidates.add(value)
        missing = sorted(value for value in candidates if value.casefold() not in known)
        if missing:
            return {'evidence':[], 'seeds':[], 'mode':self.status,
                    'reason':'unknown_account', 'unknown_accounts':missing,
                    'ranking':'Explicit account lookup precedes similarity search.',
                    'truncated':False, 'snapshot':self.graph.version}
        explicit = [a for a in accounts if a.casefold() in tokens(query)]
        explicit = sorted(set(explicit) | {known[a.casefold()] for a in (account_ids or [])})
        if scope == 'direct' and not explicit:
            return {'evidence':[], 'seeds':[], 'mode':self.status,
                    'reason':'account_required', 'truncated':False, 'snapshot':self.graph.version}
        initial = self.vector_search(query, top_k)
        direct = scope == 'direct' or (scope == 'auto' and len(explicit) == 1 and
                    bool(re.search(r'\b(?:involving|direct(?:ly)?|incident)\b', query, re.I)) and
                    not re.search(r'\b(?:path|trace|network|neighbors|neighbours|circular|cycle|hops?)\b', query, re.I))
        if direct and explicit:
            allowed = {i for i, r in self.graph.records.items()
                       if r.from_id in explicit or r.to_id in explicit}
            ranked = [hit['txn_id'] for hit in initial if hit['txn_id'] in allowed]
            ranked += sorted(allowed - set(ranked))
            return {'evidence': [{**self.graph.records[i].model_dump(mode='json'),
                                 'retrieved_by':['direct_account']} for i in ranked[:top_k]],
                    'seeds': explicit, 'mode': self.status, 'scope':'direct',
                    'ranking':'Text ranking within exact incident transfers; remaining IDs ordered deterministically.',
                    'truncated':len(ranked)>top_k, 'snapshot':self.graph.version}
        seeds = set(explicit)
        scope_truncated = False
        if explicit:
            allowed = set()
            for account in explicit[:12]:
                neighborhood = self.graph.neighbors(account, max(1, hops), 100)
                allowed.update(neighborhood['transaction_ids'])
                scope_truncated |= neighborhood['truncated']
            initial = [hit for hit in initial if hit['txn_id'] in allowed]
        else:
            for match in initial:
                r = self.graph.records[match['txn_id']]; seeds.update((r.from_id, r.to_id))
        scores = {}; reasons = {}
        for rank, hit in enumerate(initial, 1):
            scores[hit['txn_id']] = 1 / (60 + rank)
            reasons[hit['txn_id']] = [hit['source']]
        graph_ids = set(); truncated = scope_truncated
        for account in sorted(seeds)[:12]:
            if hops:
                result = self.graph.neighbors(account, hops, 100)
                graph_ids.update(result['transaction_ids']); truncated |= result['truncated']
        # Prefer direct evidence of explicit accounts; then rank by vector score and ID.
        graph_ids = sorted(graph_ids, key=lambda ident: (not bool({self.graph.records[ident].from_id, self.graph.records[ident].to_id} & set(explicit)), -scores.get(ident, 0), ident))
        for rank, ident in enumerate(graph_ids, 1):
            scores[ident] = scores.get(ident, 0) + 1 / (60 + rank)
            reasons.setdefault(ident, []).append('graph')
        ranked = sorted(scores, key=lambda ident: (-scores[ident], ident))[:top_k]
        return {'evidence': [{**self.graph.records[i].model_dump(mode='json'), 'retrieval_score': scores[i], 'retrieved_by': reasons[i]} for i in ranked], 'seeds': sorted(seeds)[:12], 'mode': self.status, 'ranking': 'RRF k=60 over text search and graph expansion; score is not confidence', 'truncated': truncated or len(seeds) > 12, 'snapshot': self.graph.version}
