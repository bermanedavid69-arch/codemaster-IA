from pathlib import Path
import os

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("CODEMASTER_DATA_DIR", str(ROOT_DIR / "data"))).resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)

HOST = os.getenv("CODEMASTER_HOST", "127.0.0.1")
PORT = int(os.getenv("CODEMASTER_PORT", "8000"))
DB_PATH = Path(os.getenv("CODEMASTER_DB", str(DATA_DIR / "codemaster.db"))).resolve()
WORKSPACE_DIR = Path(os.getenv("CODEMASTER_WORKSPACE", str(ROOT_DIR / "workspace"))).resolve()
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)

OLLAMA_URL = os.getenv("CODEMASTER_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("CODEMASTER_OLLAMA_MODEL", "qwen2.5:1.5b").strip() or "qwen2.5:1.5b"
