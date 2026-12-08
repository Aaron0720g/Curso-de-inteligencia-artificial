from __future__ import annotations

import chromadb

from app.config import CHROMA_PATH, COLLECTION_NAME


class ChromaStore:

    def __init__(self):
        CHROMA_PATH.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(CHROMA_PATH))
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    @property
    def count(self) -> int:
        return self.collection.count()

    def replace_source(self, source: str, ids: list[str], texts: list[str],
                       embeddings: list[list[float]], metadatas: list[dict]) -> int:
        self.collection.delete(where={"source": source})
        if ids:
            self.collection.add(ids=ids, documents=texts, embeddings=embeddings, metadatas=metadatas)
        return len(ids)

    def search(self, vector: list[float], top_k: int) -> list[dict]:
        if self.count == 0:
            return []
        result = self.collection.query(
            query_embeddings=[vector],
            n_results=min(top_k, self.count),
            include=["documents", "metadatas", "distances"],
        )
        hits = []
        for i, text in enumerate(result["documents"][0]):
            meta = result["metadatas"][0][i]
            distance = float(result["distances"][0][i])
            hits.append({
                "id": result["ids"][0][i],
                "source": meta.get("source", "desconocido"),
                "chunk_index": meta.get("chunk_index", 0),
                "text": text,
                "score": max(-1.0, min(1.0, 1.0 - distance)),
            })
        return hits
