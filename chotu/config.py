"""CHOTU configuration management."""
import os
import yaml
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

DEFAULT_CONFIG_PATH = Path.home() / ".chotu" / "config.yaml"

@dataclass
class OllamaConfig:
    base_url: str = "http://localhost:11434"
    default_model: str = "dolphin3:8b"
    chat_model: str = "dolphin3:8b"
    embed_model: str = "dolphin3:8b"
    timeout: int = 120

@dataclass
class DatabaseConfig:
    path: str = str(Path.home() / ".chotu" / "chotu.db")

@dataclass
class VectorStoreConfig:
    persist_dir: str = str(Path.home() / ".chotu" / "chroma")

@dataclass
class AgentConfig:
    max_iterations: int = 10
    verbose: bool = True

@dataclass
class Config:
    ollama: OllamaConfig = field(default_factory=OllamaConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    vector_store: VectorStoreConfig = field(default_factory=VectorStoreConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    project_path: Optional[str] = None

_config: Optional[Config] = None

def load_config(config_path: Optional[str] = None) -> Config:
    global _config
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
    
    cfg = Config()
    
    if path.exists():
        with open(path) as f:
            data = yaml.safe_load(f) or {}
        
        if "ollama" in data:
            for k, v in data["ollama"].items():
                if hasattr(cfg.ollama, k):
                    setattr(cfg.ollama, k, v)
        if "database" in data:
            for k, v in data["database"].items():
                if hasattr(cfg.database, k):
                    setattr(cfg.database, k, v)
        if "vector_store" in data:
            for k, v in data["vector_store"].items():
                if hasattr(cfg.vector_store, k):
                    setattr(cfg.vector_store, k, v)
        if "agent" in data:
            for k, v in data["agent"].items():
                if hasattr(cfg.agent, k):
                    setattr(cfg.agent, k, v)
    
    # Env overrides
    if os.getenv("OLLAMA_BASE_URL"):
        cfg.ollama.base_url = os.getenv("OLLAMA_BASE_URL")
    if os.getenv("CHOTU_MODEL"):
        cfg.ollama.default_model = os.getenv("CHOTU_MODEL")
    
    _config = cfg
    return cfg

def get_config() -> Config:
    global _config
    if _config is None:
        _config = load_config()
    return _config

def save_default_config():
    """Create default config file."""
    DEFAULT_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    default = {
        "ollama": {
            "base_url": "http://localhost:11434",
            "default_model": "dolphin3:8b",
            "chat_model": "dolphin3:8b",
            "embed_model": "dolphin3:8b",
            "timeout": 120
        },
        "agent": {
            "max_iterations": 10,
            "verbose": True
        }
    }
    if not DEFAULT_CONFIG_PATH.exists():
        with open(DEFAULT_CONFIG_PATH, "w") as f:
            yaml.dump(default, f, default_flow_style=False)
        print(f"Config created at {DEFAULT_CONFIG_PATH}")
