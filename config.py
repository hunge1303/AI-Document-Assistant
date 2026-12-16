import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

CHUNKS_FOLDER = os.getenv("CHUNKS_FOLDER", str(BASE_DIR / "data" / "chunks"))