"""Ollama LLM client wrapper."""
import json
import requests
from typing import Optional, Generator
from chotu.config import get_config


class OllamaClient:
    """Client for local Ollama LLM server."""

    def __init__(self):
        self.cfg = get_config().ollama

    def _url(self, path: str) -> str:
        return f"{self.cfg.base_url}{path}"

    def is_available(self) -> bool:
        try:
            r = requests.get(self._url("/api/tags"), timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def list_models(self) -> list[str]:
        try:
            r = requests.get(self._url("/api/tags"), timeout=10)
            data = r.json()
            return [m["name"] for m in data.get("models", [])]
        except Exception:
            return []

    def chat(
        self,
        messages: list[dict],
        model: Optional[str] = None,
        stream: bool = False,
        system: Optional[str] = None,
    ) -> str:
        model = model or self.cfg.default_model
        payload = {"model": model, "messages": messages, "stream": stream}
        if system:
            payload["system"] = system

        try:
            r = requests.post(
                self._url("/api/chat"),
                json=payload,
                timeout=self.cfg.timeout,
            )
            r.raise_for_status()
            return r.json()["message"]["content"]
        except requests.exceptions.ConnectionError:
            return "ERROR: Cannot connect to Ollama. Make sure it is running: `ollama serve`"
        except Exception as e:
            return f"ERROR: {e}"

    def chat_stream(
        self,
        messages: list[dict],
        model: Optional[str] = None,
        system: Optional[str] = None,
    ) -> Generator[str, None, None]:
        model = model or self.cfg.default_model
        payload = {"model": model, "messages": messages, "stream": True}
        if system:
            payload["system"] = system

        try:
            with requests.post(
                self._url("/api/chat"),
                json=payload,
                stream=True,
                timeout=self.cfg.timeout,
            ) as r:
                r.raise_for_status()
                for line in r.iter_lines():
                    if line:
                        data = json.loads(line)
                        chunk = data.get("message", {}).get("content", "")
                        if chunk:
                            yield chunk
                        if data.get("done"):
                            break
        except Exception as e:
            yield f"ERROR: {e}"

    def embed(self, text: str, model: Optional[str] = None) -> list[float]:
        model = model or self.cfg.embed_model
        try:
            # Try newer /api/embed endpoint first
            r = requests.post(
                self._url("/api/embed"),
                json={"model": model, "input": text},
                timeout=60,
            )
            r.raise_for_status()
            data = r.json()
            if "embeddings" in data and data["embeddings"]:
                return data["embeddings"][0]
            if "embedding" in data:
                return data["embedding"]
        except Exception:
            pass
        try:
            # Fallback to older /api/embeddings endpoint
            r = requests.post(
                self._url("/api/embeddings"),
                json={"model": model, "prompt": text},
                timeout=60,
            )
            r.raise_for_status()
            return r.json()["embedding"]
        except Exception:
            # Fallback: simple hash-based pseudo-embedding for testing
            import hashlib
            h = hashlib.sha256(text.encode()).digest()
            return [b / 255.0 for b in h[:384]]


class ModelRouter:
    """Routes tasks to the best local model."""

    RULES = {
        "code": "dolphin3:8b",
        "debug": "dolphin3:8b",
        "test": "dolphin3:8b",
        "refactor": "dolphin3:8b",
        "plan": "nous-hermes2-mixtral:latest",
        "chat": "nous-hermes2-mixtral:latest",
        "explain": "nous-hermes2-mixtral:latest",
    }

    def __init__(self):
        self.client = OllamaClient()

    def get_model(self, task_type: str) -> str:
        cfg = get_config().ollama
        model = self.RULES.get(task_type, cfg.default_model)
        available = self.client.list_models()
        if available and model not in available:
            # Fallback to first available model
            return available[0] if available else cfg.default_model
        return model

    def route(self, task_type: str, messages: list[dict], system: Optional[str] = None) -> str:
        model = self.get_model(task_type)
        return self.client.chat(messages, model=model, system=system)
