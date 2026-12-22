"""Runtime configuration (overridable with environment variables)."""
import os

MAX_FILE_BYTES = int(os.getenv("CAREERPATH_MAX_FILE_MB", "2")) * 1024 * 1024
MAX_TEXT_CHARS = 30_000

CORS_ORIGINS = [
    o.strip()
    for o in os.getenv("CAREERPATH_CORS_ORIGINS", "http://localhost:5175,http://127.0.0.1:5175").split(",")
    if o.strip()
]
