"""Dependency graph for codebase impact analysis."""
import ast
import re
from pathlib import Path
from chotu.intelligence.parser import SKIP_DIRS


class DependencyGraph:
    """Builds and queries a file/function dependency graph."""

    def __init__(self):
        try:
            import networkx as nx
            self.graph = nx.DiGraph()
            self._nx = nx
        except ImportError:
            self.graph = None
            self._nx = None

    def build(self, project_path: str):
        """Scan project and build import/call dependency graph."""
        if self.graph is None:
            return

        p = Path(project_path)
        for f in p.rglob("*.py"):
            if any(s in str(f) for s in SKIP_DIRS):
                continue
            fstr = str(f.relative_to(p))
            self.graph.add_node(fstr, kind="file")
            self._parse_imports(f, fstr, project_path)

    def _parse_imports(self, filepath: Path, node_name: str, project_root: str):
        try:
            source = filepath.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(source)
            root = Path(project_root)

            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    # Convert module path to file path
                    parts = node.module.split(".")
                    candidate = root / Path(*parts).with_suffix(".py")
                    if candidate.exists():
                        target = str(candidate.relative_to(root))
                        self.graph.add_node(target, kind="file")
                        self.graph.add_edge(node_name, target, kind="import")
        except Exception:
            pass

    def impact_analysis(self, file_path: str) -> list[str]:
        """Return all files that depend on the given file."""
        if self.graph is None or file_path not in self.graph:
            return []
        try:
            return list(self._nx.ancestors(self.graph, file_path))
        except Exception:
            return []

    def dependencies(self, file_path: str) -> list[str]:
        """Return files that this file depends on."""
        if self.graph is None or file_path not in self.graph:
            return []
        return list(self.graph.successors(file_path))

    def to_dict(self) -> dict:
        """Serialize graph for dashboard visualization."""
        if self.graph is None:
            return {"nodes": [], "edges": []}
        return {
            "nodes": [{"id": n, **self.graph.nodes[n]} for n in self.graph.nodes],
            "edges": [{"source": u, "target": v} for u, v in self.graph.edges],
        }
