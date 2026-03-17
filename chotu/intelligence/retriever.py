"""Retriever - semantic search and context compression."""
from chotu.intelligence.vector_store import VectorStore
from chotu.intelligence.embedder import Embedder


class CodeRetriever:
    """Retrieves relevant code context for a query."""

    def __init__(self):
        self.store = VectorStore()
        self.embedder = Embedder()

    def search(self, query: str, k: int = 6) -> list[dict]:
        """Return top-k semantically similar code chunks."""
        if self.store.count() == 0:
            return []
        embedding = self.embedder.embed_text(query)
        return self.store.query(embedding, k=k)

    def build_context(self, query: str, max_tokens: int = 3000) -> str:
        """Build a context string from relevant chunks, respecting token budget."""
        results = self.search(query, k=8)
        if not results:
            return ""

        parts = []
        used = 0
        seen_files = set()

        for r in results:
            content = r["content"]
            meta = r["metadata"]
            tokens = len(content.split()) * 4 // 3

            if used + tokens > max_tokens:
                break

            file = meta.get("file", "unknown")
            label = f"### {file} (line {meta.get('line_start', '?')})\n"
            parts.append(label + content)
            used += tokens
            seen_files.add(file)

        if not parts:
            return ""

        header = f"// Relevant code context ({len(parts)} chunks from {len(seen_files)} files)\n\n"
        return header + "\n\n---\n\n".join(parts)

    def search_by_file(self, file_path: str, k: int = 10) -> list[dict]:
        """Get all chunks for a specific file."""
        if self.store.count() == 0:
            return []
        embedding = self.embedder.embed_text(file_path)
        return self.store.query(embedding, k=k, where={"file": file_path})
