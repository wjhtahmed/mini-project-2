
import os
from pathlib import Path

# Resolve project paths
DEFAULT_BASE_DIR = Path(__file__).resolve().parents[1]
BASE_DIR = Path(os.getenv("PROJECT_ROOT", str(DEFAULT_BASE_DIR))).expanduser().resolve()

# Writable directories
if os.getenv("VERCEL"):
    DATA_DIR = Path("/tmp/data")
    CACHE_DIR = Path("/tmp/.cache")
else:
    DATA_DIR = BASE_DIR / "data"
    CACHE_DIR = BASE_DIR / ".cache"

DATA_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = DATA_DIR / "reviews.db"

# Application Settings
APP_TITLE = "AI Code Review & Bug Detection System"
APP_VERSION = "2.0.0"
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))

# Default AI Settings
DEFAULT_AI_PROVIDER = "built-in"
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
