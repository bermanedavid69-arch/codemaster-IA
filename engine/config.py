from pathlib import Path
import os
from dotenv import load_dotenv

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
load_dotenv(ENGINE_DIR / ".env")

DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

HOST = os.getenv("CODEMASTER_HOST", "127.0.0.1")
PORT = int(os.getenv("CODEMASTER_PORT", "8000"))
DB_PATH = Path(os.getenv("CODEMASTER_DB", str(DATA_DIR / "codemaster.db")))
OLLAMA_URL = os.getenv("CODEMASTER_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("CODEMASTER_OLLAMA_MODEL", "").strip()
OLLAMA_TIMEOUT = int(os.getenv("CODEMASTER_OLLAMA_TIMEOUT", "120"))
OLLAMA_KEEP_ALIVE = os.getenv("CODEMASTER_OLLAMA_KEEP_ALIVE", "10m")

MODEL_TEMPERATURE = float(os.getenv("CODEMASTER_TEMPERATURE", "0.7"))
MODEL_CONTEXT_SIZE = int(os.getenv("CODEMASTER_CONTEXT_SIZE", "2048"))
MODEL_MAX_OUTPUT = int(os.getenv("CODEMASTER_MAX_OUTPUT", "384"))
MAX_HISTORY_MESSAGES = int(os.getenv("CODEMASTER_MAX_HISTORY_MESSAGES", "16"))
MAX_CONTEXT_CHARS = int(os.getenv("CODEMASTER_MAX_CONTEXT_CHARS", "10000"))
