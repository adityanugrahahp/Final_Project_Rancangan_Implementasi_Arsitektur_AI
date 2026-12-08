"""Vercel entrypoint: exposes the FastAPI app (customer chat page at /)."""
from app.main import app  # noqa: F401
