"""Semantic code chunker for RAG indexing."""
from dataclasses import dataclass, field
from chotu.intelligence.parser import ParsedFile, CodeElement


@dataclass
class CodeChunk:
    id: str
    content: str
    file: str
    language: str
    chunk_type: str  # function, class, block, doc
    line_start: int
    line_end: int
    metadata: dict = field(default_factory=dict)

    @property
    def tokens(self) -> int:
        return len(self.content.split()) * 4 // 3  # rough estimate


class CodeChunker:
    """Splits parsed files into semantic chunks for embedding."""

    MAX_CHUNK_TOKENS = 400
    OVERLAP_LINES = 3

    def chunk_file(self, parsed: ParsedFile) -> list[CodeChunk]:
        chunks = []

        if parsed.error or not parsed.raw_content:
            return chunks

        # Element-based chunks (functions, classes)
        used_ranges = set()
        for el in parsed.elements:
            if el.kind in ("function", "class") and el.source:
                chunk_id = f"{parsed.path}:{el.line_start}:{el.name}"
                chunks.append(CodeChunk(
                    id=chunk_id,
                    content=f"# {el.kind}: {el.name} (line {el.line_start})\n{el.source}",
                    file=parsed.path,
                    language=parsed.language,
                    chunk_type=el.kind,
                    line_start=el.line_start,
                    line_end=el.line_end,
                    metadata={"name": el.name, "docstring": el.docstring or ""},
                ))
                for ln in range(el.line_start, el.line_end + 1):
                    used_ranges.add(ln)

        # Line-block chunks for remaining content
        lines = parsed.raw_content.split("\n")
        block, block_start = [], 1

        for i, line in enumerate(lines, 1):
            if i in used_ranges:
                if block:
                    self._flush_block(chunks, block, block_start, i - 1, parsed)
                    block, block_start = [], i + 1
                continue
            block.append(line)
            if len(block) >= 50:
                self._flush_block(chunks, block, block_start, i, parsed)
                block = block[-self.OVERLAP_LINES:]
                block_start = i - self.OVERLAP_LINES + 1

        if block:
            self._flush_block(chunks, block, block_start, len(lines), parsed)

        return chunks

    def _flush_block(self, chunks, lines, start, end, parsed: ParsedFile):
        content = "\n".join(lines).strip()
        if len(content) < 30:
            return
        chunk_id = f"{parsed.path}:{start}:block"
        chunks.append(CodeChunk(
            id=chunk_id,
            content=content[:1200],
            file=parsed.path,
            language=parsed.language,
            chunk_type="block",
            line_start=start,
            line_end=end,
        ))
