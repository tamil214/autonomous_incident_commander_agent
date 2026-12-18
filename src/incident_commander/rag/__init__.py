"""Retrieval-augmented generation over the Incident Commander corpus.

Chunking, embedding, vector storage (Chroma), and the retrieve-augment-
generate loop behind ``POST /ask``.
"""

from incident_commander.rag.chunking import Chunk, chunk_corpus, chunk_document
from incident_commander.rag.pipeline import AskResult, RAGPipeline
from incident_commander.rag.store import SearchResult, VectorStore

__all__ = [
    "AskResult",
    "Chunk",
    "RAGPipeline",
    "SearchResult",
    "VectorStore",
    "chunk_corpus",
    "chunk_document",
]
