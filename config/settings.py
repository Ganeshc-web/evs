import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

UPLOAD_DIR = BASE_DIR / "data" / "uploads"
CHROMA_DIR = BASE_DIR / "data" / "chroma_db"
DATABASE_PATH = BASE_DIR / "data" / "ecoquiz.db"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
CHROMA_DIR.mkdir(parents=True, exist_ok=True)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.8-flash"
)

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "gemini-embedding-001"
)

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

APP_NAME = "EcoQuiz AI"

ADMIN_INVITE_CODE = os.getenv(
    "ADMIN_INVITE_CODE",
    "ECOQUIZ-ADMIN"
)