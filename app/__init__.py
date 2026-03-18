"""
Core application package for the payroll automation service.

This package exposes the FastAPI app instance via ``create_app`` so it can be
used both by the CLI entrypoint and ASGI servers (e.g. uvicorn, gunicorn).
"""

from .main import create_app

__all__ = ["create_app"]

