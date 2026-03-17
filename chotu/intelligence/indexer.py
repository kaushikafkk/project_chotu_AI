"""Project indexer - orchestrates Parser → Chunker → Embedder → VectorStore."""
import hashlib
import json
import time
from pathlib import Path
from chotu.intelligence.parser import CodeParser, SKIP_DIRS, LANGUAGE_MAP
from chotu.intelligence.chunker import CodeChunker
from chotu.intelligence.embedder import Embedder
from chotu.intelligence.vector_store import VectorStore
from chotu.config import get_config

HASH_CACHE_FILE = Path.home() / ".CHOTU" / "file_hashes.json"


def _file_hash(path: str) -> str:
    try:
        return hashlib.md5(Path(path).read_bytes()).hexdigest()
    except Exception:
        return ""


class ProjectIndexer:
    """Indexes an entire project into the vector store."""

    def __init__(self):
        self.parser = CodeParser()
        self.chunker = CodeChunker()
        self.embedder = Embedder()
        self.store = VectorStore()
        self._hashes: dict = {}
        self._load_hashes()

    def _load_hashes(self):
        try:
            if HASH_CACHE_FILE.exists():
                self._hashes = json.loads(HASH_CACHE_FILE.read_text())
        except Exception:
            self._hashes = {}

    def _save_hashes(self):
        try:
            HASH_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
            HASH_CACHE_FILE.write_text(json.dumps(self._hashes))
        except Exception:
            pass

    def _collect_files(self, project_path: str) -> list[str]:
        files = []
        p = Path(project_path)
        for f in sorted(p.rglob("*")):
            if f.is_file() and not any(s in str(f) for s in SKIP_DIRS):
                if f.suffix.lower() in LANGUAGE_MAP and f.suffix.lower() not in (".md", ".txt"):
                    if f.stat().st_size < 500_000:  # skip huge files
                        files.append(str(f))
        return files[:300]

    def index(self, project_path: str, force: bool = False, verbose: bool = True) -> dict:
        """Index project, skipping unchanged files. Returns stats."""
        start = time.time()
        files = self._collect_files(project_path)
        
        new_files, changed, skipped = [], [], []
        for f in files:
            h = _file_hash(f)
            if force or self._hashes.get(f) != h:
                if f in self._hashes:
                    changed.append(f)
                    self.store.delete_by_file(f)
                else:
                    new_files.append(f)
                self._hashes[f] = h
            else:
                skipped.append(f)

        to_index = new_files + changed
        total_chunks = 0

        if verbose:
            print(f"Files: {len(to_index)} to index, {len(skipped)} unchanged")

        for i, fpath in enumerate(to_index):
            if verbose:
                print(f"  [{i+1}/{len(to_index)}] {Path(fpath).name}")
            try:
                parsed = self.parser.parse_file(fpath)
                chunks = self.chunker.chunk_file(parsed)
                if chunks:
                    embeddings = self.embedder.embed_chunks(chunks)
                    self.store.add(chunks, embeddings)
                    total_chunks += len(chunks)
            except Exception as e:
                if verbose:
                    print(f"    Warning: {e}")

        self._save_hashes()
        elapsed = time.time() - start

        stats = {
            "files_indexed": len(to_index),
            "files_skipped": len(skipped),
            "chunks_added": total_chunks,
            "total_chunks": self.store.count(),
            "elapsed_seconds": round(elapsed, 2),
        }
        if verbose:
            print(f"\nDone! {total_chunks} chunks added in {elapsed:.1f}s")
            print(f"Total chunks in store: {self.store.count()}")
        return stats
