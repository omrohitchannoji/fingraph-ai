"""Explicit one-time download, never silently performed on an investigator request."""
from app.config import settings

def main():
    from sentence_transformers import SentenceTransformer
    import spacy.cli
    config=settings()
    SentenceTransformer(config.embedding_model)
    spacy.cli.download(config.spacy_model)
    print('Embedding and spaCy models are available. Set EMBEDDING_MODE=semantic and restart the API.')

if __name__=='__main__': main()
