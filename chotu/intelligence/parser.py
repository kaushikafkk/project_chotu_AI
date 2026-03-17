"""Code parser - extracts structure from source files."""
import ast
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class CodeElement:
    name: str
    kind: str  # function, class, import, variable
    file: str
    line_start: int
    line_end: int
    docstring: Optional[str] = None
    source: str = ""


@dataclass
class ParsedFile:
    path: str
    language: str
    elements: list[CodeElement] = field(default_factory=list)
    raw_content: str = ""
    error: Optional[str] = None


LANGUAGE_MAP = {
    ".py": "python", ".js": "javascript", ".ts": "typescript",
    ".jsx": "javascript", ".tsx": "typescript", ".go": "go",
    ".rs": "rust", ".java": "java", ".cpp": "cpp", ".c": "c",
    ".cs": "csharp", ".rb": "ruby", ".php": "php",
    ".md": "markdown", ".txt": "text", ".yaml": "yaml", ".yml": "yaml",
    ".json": "json", ".toml": "toml", ".sh": "shell",
}

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv",
             "dist", "build", ".mypy_cache", ".pytest_cache"}


def detect_language(path: str) -> str:
    ext = Path(path).suffix.lower()
    return LANGUAGE_MAP.get(ext, "text")


class CodeParser:
    """Parses source files into structured elements."""

    def parse_file(self, path: str) -> ParsedFile:
        try:
            content = Path(path).read_text(encoding="utf-8", errors="replace")
            lang = detect_language(path)
            parsed = ParsedFile(path=path, language=lang, raw_content=content)

            if lang == "python":
                self._parse_python(parsed, content)
            else:
                self._parse_generic(parsed, content)

            return parsed
        except Exception as e:
            return ParsedFile(path=path, language="text", error=str(e))

    def _parse_python(self, parsed: ParsedFile, content: str):
        try:
            tree = ast.parse(content)
            lines = content.split("\n")

            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    end = getattr(node, "end_lineno", node.lineno + 5)
                    src = "\n".join(lines[node.lineno - 1:end])
                    doc = ast.get_docstring(node)
                    parsed.elements.append(CodeElement(
                        name=node.name, kind="function", file=parsed.path,
                        line_start=node.lineno, line_end=end,
                        docstring=doc, source=src[:500],
                    ))
                elif isinstance(node, ast.ClassDef):
                    end = getattr(node, "end_lineno", node.lineno + 10)
                    src = "\n".join(lines[node.lineno - 1:end])
                    doc = ast.get_docstring(node)
                    parsed.elements.append(CodeElement(
                        name=node.name, kind="class", file=parsed.path,
                        line_start=node.lineno, line_end=end,
                        docstring=doc, source=src[:500],
                    ))
                elif isinstance(node, (ast.Import, ast.ImportFrom)):
                    names = []
                    if isinstance(node, ast.Import):
                        names = [a.name for a in node.names]
                    else:
                        mod = node.module or ""
                        names = [f"{mod}.{a.name}" for a in node.names]
                    parsed.elements.append(CodeElement(
                        name=", ".join(names), kind="import", file=parsed.path,
                        line_start=node.lineno, line_end=node.lineno, source="",
                    ))
        except SyntaxError:
            self._parse_generic(parsed, content)

    def _parse_generic(self, parsed: ParsedFile, content: str):
        """Basic regex-based parsing for non-Python files."""
        patterns = [
            (r"^(?:export\s+)?(?:async\s+)?function\s+(\w+)", "function"),
            (r"^(?:export\s+)?class\s+(\w+)", "class"),
            (r"^(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\(", "function"),
            (r"^def\s+(\w+)", "function"),
            (r"^func\s+(\w+)", "function"),
            (r"^pub\s+fn\s+(\w+)", "function"),
        ]
        lines = content.split("\n")
        for i, line in enumerate(lines):
            for pattern, kind in patterns:
                m = re.match(pattern, line.strip())
                if m:
                    end = min(i + 20, len(lines))
                    parsed.elements.append(CodeElement(
                        name=m.group(1), kind=kind, file=parsed.path,
                        line_start=i + 1, line_end=end,
                        source="\n".join(lines[i:end])[:300],
                    ))

    def parse_directory(self, path: str, max_files: int = 200) -> list[ParsedFile]:
        results = []
        p = Path(path)
        for f in sorted(p.rglob("*")):
            if len(results) >= max_files:
                break
            if f.is_file() and not any(s in str(f) for s in SKIP_DIRS):
                ext = f.suffix.lower()
                if ext in LANGUAGE_MAP and ext not in (".md", ".txt", ".json"):
                    results.append(self.parse_file(str(f)))
        return results
