import threading
import logging
from app.graph import Graph
from app.retrieval import Retriever
from app.enrichment import Enricher
from app.agent import Investigator


class ProjectionUnavailable(RuntimeError):
    """Safe public boundary for failed database/graph/index refresh."""


class Service:
    def __init__(self, ledger, config):
        self.ledger = ledger; self.config = config; self.lock = threading.RLock()
        self.graph = None; self.retriever = None; self.enricher = Enricher(config.spacy_model, config)

    def refresh(self):
        # Serialize projection publication. In-flight investigations keep their immutable snapshot.
        with self.lock:
            graph = Graph(self.ledger.records(self.config.max_snapshot_records))
            if self.graph and graph.version == self.graph.version:
                return
            enrichments = {}
            for ident, record in graph.records.items():
                enrichments[ident] = self.enricher.extract(record)
                self.ledger.save_enrichment(ident, enrichments[ident])
            graph = Graph(list(graph.records.values()), enrichments)
            retriever = Retriever(graph, self.config, enrichments)
            self.graph = graph; self.retriever = retriever

    def snapshot(self):
        try:
            self.refresh()
        except Exception as exc:
            logging.getLogger(__name__).warning('Projection refresh failed (%s)', type(exc).__name__)
            raise ProjectionUnavailable('Transaction evidence is temporarily unavailable. Try again later.') from exc
        with self.lock:
            return self.graph, self.retriever

    def ingest(self, records):
        with self.lock:
            result = self.ledger.ingest(records)
            try:
                self.refresh()
                result['projection'] = 'ready'
            except Exception:
                result['projection'] = 'pending_rebuild'
            return result

    def investigate(self, query, mode):
        graph, retriever = self.snapshot()
        result = Investigator(graph, retriever, self.config).run(query, mode)
        self.ledger.save_investigation(result)
        return result
