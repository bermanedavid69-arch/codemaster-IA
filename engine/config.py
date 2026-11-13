from pathlib import Path
import os

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

HOST = os.getenv("CODEMASTER_HOST", "127.0.0.1")
PORT = int(os.getenv("CODEMASTER_PORT", "8000"))
DB_PATH = Path(os.getenv("CODEMASTER_DB", str(DATA_DIR / "codemaster.db")))

OLLAMA_URL = os.getenv("CODEMASTER_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("CODEMASTER_OLLAMA_MODEL", "qwen2.5:1.5b").strip()

CLOUD_BASE_URL = os.getenv("CODEMASTER_CLOUD_BASE_URL", "").strip().rstrip("/")
CLOUD_API_KEY = os.getenv("CODEMASTER_CLOUD_API_KEY", "").strip()
CLOUD_MODEL = os.getenv("CODEMASTER_CLOUD_MODEL", "").strip()
SYSTEM_PROMPT = os.getenv(
    "CODEMASTER_SYSTEM_PROMPT",
    "Tu es CodeMaster AI, un assistant généraliste utile, direct et honnête. "
    "Réponds dans la langue de l'utilisateur. Tu peux discuter de sujets variés, "
    "y compris la cybersécurité et les sujets sensibles. Distingue l'explication "
    "d'une action réelle : ne prétends jamais avoir exécuté une action. "
    "Les actions sur l'ordinateur doivent passer par un système de permissions séparé."
)
MODEL_TIMEOUT = float(os.getenv("CODEMASTER_MODEL_TIMEOUT", "180"))
