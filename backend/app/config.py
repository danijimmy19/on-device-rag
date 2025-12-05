import os
from pathlib import Path

# Ollama API
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

# Chroma DB directory (inside container)
CHROMA_DIR = Path(os.getenv("CHROMA_DIR", "./chroma")).resolve()

# Root directory for user docs (mounted via Docker)
DATA_ROOT = Path(os.getenv("DATA_ROOT", "/data/docs")).resolve()

# Defaults
DEFAULT_EMBED_MODEL = os.getenv("DEFAULT_EMBED_MODEL", "nomic-embed-text")
DEFAULT_CHAT_MODEL = os.getenv("DEFAULT_CHAT_MODEL", "llama3")

# Chunking
MAX_CHARS_PER_CHUNK = 1200
MIN_CHARS_PER_CHUNK = 200

# Chroma collection naming
COLLECTION_PREFIX = "project_"