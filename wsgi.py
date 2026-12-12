"""WSGI entrypoint for Gunicorn (cr-dev-2026.service -> wsgi:app)."""

from app import app

__all__ = ["app"]
