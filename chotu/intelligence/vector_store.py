"""ChromaDB vector store wrapper."""
import hashlib
from typing import Optional
from chotu.config import get_config


class VectorStore:
    """Local vector store using ChromaDB."""

    def __init__(self, collection_name: str = "CHOTU"):
        self.cfg = get_config()
        self._client = None
        self._collection = None
        self.collection_name = collection_name

    def _get_collection(self):
        if self._collection is not None:
            return self._collection
        try:
            import chromadb
            self._client = chromadb.PersistentClient(path=self.cfg.vector_store.persist_dir)
            self._collection = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
        except ImportError:
            raise RuntimeError("chromadb not installed. Run: pip install chromadb")
        return self._collection

    def add(self, chunks: list, embeddings: list[list[float]]):
        """Add chunks with their embeddings."""
        col = self._get_collection()
        ids, docs, metas, embeds = [], [], [], []

        for chunk, emb in zip(chunks, embeddings):
            # Deduplicate by id
            ids.append(chunk.id)
            docs.append(chunk.content[:2000])
            metas.append({
                "file": chunk.file,
                "language": chunk.language,
                "chunk_type": chunk.chunk_type,
                "line_start": chunk.line_start,
                "line_end": chunk.line_end,
                "name": chunk.metadata.get("name", ""),
            })
            embeds.append(emb)

        if ids:
            # Upsert in batches of 100
            for i in range(0, len(ids), 100):
                col.upsert(
                    ids=ids[i:i+100],
                    documents=docs[i:i+100],
                    metadatas=metas[i:i+100],
                    embeddings=embeds[i:i+100],
                )

    def query(self, embedding: list[float], k: int = 5, where: Optional[dict] = None) -> list[dict]:
        """Return top-k similar chunks."""
        col = self._get_collection()
        try:
            kwargs = {"query_embeddings": [embedding], "n_results": min(k, max(1, col.count()))}
            if where:
                kwargs["where"] = where
            results = col.query(**kwargs)
            items = []
            for i, doc in enumerate(results["documents"][0]):
                items.append({
                    "content": doc,
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i] if results.get("distances") else 0,
                })
            return items
        except Exception:
            return []

    def delete_by_file(self, file_path: str):
        col = self._get_collection()
        try:
            col.delete(where={"file": file_path})
        except Exception:
            pass

    def count(self) -> int:
        try:
            return self._get_collection().count()
        except Exception:
            return 0

    def reset(self):
        try:
            import chromadb
            self._client = chromadb.PersistentClient(path=self.cfg.vector_store.persist_dir)
            self._client.delete_collection(self.collection_name)
            self._collection = None
        except Exception:
            pass
