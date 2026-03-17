"""Embedding generation via Ollama."""
from chotu.llm.client import OllamaClient
from chotu.intelligence.chunker import CodeChunk


class Embedder:
    """Generates vector embeddings for code chunks."""

    def __init__(self):
        self.client = OllamaClient()

    def embed_text(self, text: str) -> list[float]:
        return self.client.embed(text)

    def embed_chunks(self, chunks: list[CodeChunk], verbose: bool = False) -> list[list[float]]:
        embeddings = []
        total = len(chunks)
        for i, chunk in enumerate(chunks):
            if verbose and i % 10 == 0:
                print(f"  Embedding {i+1}/{total}...")
            text = f"{chunk.chunk_type} in {chunk.file}:\n{chunk.content}"
            embeddings.append(self.client.embed(text))
        return embeddings
