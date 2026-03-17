"""CHOTU test suite."""
import pytest
import tempfile
import os
from pathlib import Path


# ── Tool tests ─────────────────────────────────────────────────────────────────

class TestFileTools:
    def test_write_and_read(self, tmp_path):
        from chotu.tools.file_tools import WriteFileTool, ReadFileTool
        w = WriteFileTool()
        r = ReadFileTool()
        p = str(tmp_path / "test.txt")
        result = w.run(path=p, content="hello CHOTU")
        assert result.success
        result = r.run(path=p)
        assert result.success
        assert "hello CHOTU" in result.output

    def test_read_missing_file(self):
        from chotu.tools.file_tools import ReadFileTool
        r = ReadFileTool()
        result = r.run(path="/nonexistent/file.txt")
        assert not result.success
        assert "not found" in result.error.lower()

    def test_list_files(self, tmp_path):
        from chotu.tools.file_tools import ListFilesTool, WriteFileTool
        w = WriteFileTool()
        w.run(path=str(tmp_path / "a.py"), content="x=1")
        w.run(path=str(tmp_path / "b.py"), content="y=2")
        lister = ListFilesTool()
        result = lister.run(path=str(tmp_path))
        assert result.success
        assert "a.py" in result.output
        assert "b.py" in result.output

    def test_write_creates_dirs(self, tmp_path):
        from chotu.tools.file_tools import WriteFileTool
        w = WriteFileTool()
        p = str(tmp_path / "deep" / "nested" / "file.py")
        result = w.run(path=p, content="# test")
        assert result.success
        assert Path(p).exists()


class TestTerminalTools:
    def test_run_simple_command(self):
        from chotu.tools.terminal_tools import RunTerminalTool
        t = RunTerminalTool()
        result = t.run(command="echo hello")
        assert result.success
        assert "hello" in result.output

    def test_run_python(self):
        from chotu.tools.terminal_tools import RunTerminalTool
        t = RunTerminalTool()
        result = t.run(command='python3 -c "print(1+1)"')
        assert result.success
        assert "2" in result.output

    def test_blocked_command(self):
        from chotu.tools.terminal_tools import RunTerminalTool
        t = RunTerminalTool()
        result = t.run(command="rm -rf /")
        assert not result.success
        assert "Blocked" in result.error


class TestToolRegistry:
    def test_registry(self):
        from chotu.tools import build_default_registry
        reg = build_default_registry()
        tools = reg.all_tools()
        assert len(tools) >= 8
        names = [t.name for t in tools]
        assert "read_file" in names
        assert "write_file" in names
        assert "run_terminal" in names
        assert "git_status" in names

    def test_unknown_tool(self):
        from chotu.tools import build_default_registry
        reg = build_default_registry()
        result = reg.run("nonexistent_tool", {})
        assert not result.success


# ── Parser tests ───────────────────────────────────────────────────────────────

class TestCodeParser:
    def test_parse_python(self, tmp_path):
        from chotu.intelligence.parser import CodeParser
        f = tmp_path / "sample.py"
        f.write_text("""
def add(a, b):
    \"\"\"Add two numbers.\"\"\"
    return a + b

class Calculator:
    def multiply(self, x, y):
        return x * y
""")
        parser = CodeParser()
        parsed = parser.parse_file(str(f))
        assert parsed.language == "python"
        assert parsed.error is None
        names = [e.name for e in parsed.elements]
        assert "add" in names
        assert "Calculator" in names

    def test_parse_docstring(self, tmp_path):
        from chotu.intelligence.parser import CodeParser
        f = tmp_path / "doc.py"
        f.write_text('def greet(name):\n    """Say hello."""\n    return f"Hello {name}"')
        parser = CodeParser()
        parsed = parser.parse_file(str(f))
        funcs = [e for e in parsed.elements if e.name == "greet"]
        assert funcs
        assert funcs[0].docstring == "Say hello."

    def test_detect_language(self):
        from chotu.intelligence.parser import detect_language
        assert detect_language("app.py") == "python"
        assert detect_language("index.js") == "javascript"
        assert detect_language("main.go") == "go"
        assert detect_language("unknown.xyz") == "text"


class TestCodeChunker:
    def test_chunking(self, tmp_path):
        from chotu.intelligence.parser import CodeParser
        from chotu.intelligence.chunker import CodeChunker
        f = tmp_path / "mod.py"
        f.write_text("\n".join([f"def func_{i}():\n    return {i}\n" for i in range(10)]))
        parser = CodeParser()
        chunker = CodeChunker()
        parsed = parser.parse_file(str(f))
        chunks = chunker.chunk_file(parsed)
        assert len(chunks) > 0
        for c in chunks:
            assert c.content
            assert c.file == str(f)
            assert c.tokens > 0


# ── Memory tests ───────────────────────────────────────────────────────────────

class TestMemoryManager:
    def test_store_and_retrieve(self, tmp_path, monkeypatch):
        monkeypatch.setenv("HOME", str(tmp_path))
        from chotu.config import Config, DatabaseConfig
        import chotu.config as cfg_mod
        cfg = Config()
        cfg.database.path = str(tmp_path / "test.db")
        cfg_mod._config = cfg

        from chotu.memory.manager import MemoryManager
        mem = MemoryManager()
        task_id = mem.store_task("coder", "write hello world", "print('hello')", "/test")
        assert task_id > 0

        tasks = mem.recent_tasks(5)
        assert len(tasks) == 1
        assert tasks[0]["task_type"] == "coder"

    def test_preferences(self, tmp_path, monkeypatch):
        monkeypatch.setenv("HOME", str(tmp_path))
        from chotu.config import Config
        import chotu.config as cfg_mod
        cfg = Config()
        cfg.database.path = str(tmp_path / "pref.db")
        cfg_mod._config = cfg

        from chotu.memory.manager import MemoryManager
        mem = MemoryManager()
        mem.set_preference("code_style", "Google docstrings")
        assert mem.get_preference("code_style") == "Google docstrings"
        assert "code_style" in mem.all_preferences()

    def test_feedback(self, tmp_path, monkeypatch):
        monkeypatch.setenv("HOME", str(tmp_path))
        from chotu.config import Config
        import chotu.config as cfg_mod
        cfg = Config()
        cfg.database.path = str(tmp_path / "fb.db")
        cfg_mod._config = cfg

        from chotu.memory.manager import MemoryManager
        mem = MemoryManager()
        tid = mem.store_task("coder", "task", "output")
        mem.mark_feedback(tid, True)
        tasks = mem.recent_tasks(1)
        assert tasks[0]["accepted"] == 1

    def test_stats(self, tmp_path, monkeypatch):
        monkeypatch.setenv("HOME", str(tmp_path))
        from chotu.config import Config
        import chotu.config as cfg_mod
        cfg = Config()
        cfg.database.path = str(tmp_path / "stats.db")
        cfg_mod._config = cfg

        from chotu.memory.manager import MemoryManager
        mem = MemoryManager()
        mem.store_task("coder", "a", "b")
        mem.store_task("debugger", "c", "d")
        stats = mem.stats()
        assert stats["tasks"] == 2


# ── LLM client tests (mocked) ──────────────────────────────────────────────────

class TestOllamaClient:
    def test_unavailable(self, monkeypatch):
        from chotu.llm.client import OllamaClient
        client = OllamaClient()
        # Point to non-existent server
        client.cfg.base_url = "http://localhost:19999"
        assert not client.is_available()

    def test_chat_connection_error(self, monkeypatch):
        from chotu.llm.client import OllamaClient
        client = OllamaClient()
        client.cfg.base_url = "http://localhost:19999"
        result = client.chat([{"role": "user", "content": "hi"}])
        assert "ERROR" in result

    def test_embed_fallback(self, monkeypatch):
        from chotu.llm.client import OllamaClient
        client = OllamaClient()
        client.cfg.base_url = "http://localhost:19999"
        emb = client.embed("hello world")
        assert isinstance(emb, list)
        assert len(emb) > 0


# ── Config tests ───────────────────────────────────────────────────────────────

class TestConfig:
    def test_defaults(self):
        from chotu.config import Config
        cfg = Config()
        assert cfg.ollama.base_url == "http://localhost:11434"
        assert cfg.agent.max_iterations == 10

    def test_env_override(self, monkeypatch):
        import chotu.config as cfg_mod
        cfg_mod._config = None
        monkeypatch.setenv("OLLAMA_BASE_URL", "http://custom:11434")
        monkeypatch.setenv("CHOTU_MODEL", "llama3:8b")
        cfg = cfg_mod.load_config()
        assert cfg.ollama.base_url == "http://custom:11434"
        assert cfg.ollama.default_model == "llama3:8b"
        cfg_mod._config = None
