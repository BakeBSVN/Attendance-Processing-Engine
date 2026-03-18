from __future__ import annotations

import logging
from logging.config import dictConfig

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import payroll, upload


def configure_logging() -> None:
    """
    Configure structured logging for the service.

    Logs are emitted as simple JSON objects so they can be processed
    easily by log aggregators.
    """
    dictConfig(
        {
            "version": 1,
            "formatters": {
                "json": {
                    "format": '{"level": "%(levelname)s", '
                    '"logger": "%(name)s", '
                    '"message": "%(message)s"}'
                }
            },
            "handlers": {
                "default": {
                    "level": "INFO",
                    "class": "logging.StreamHandler",
                    "formatter": "json",
                }
            },
            "loggers": {
                "": {"handlers": ["default"], "level": "INFO"},
            },
        }
    )


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    configure_logging()
    app = FastAPI(title="Payroll Automation Service", version="1.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(upload.router, prefix="/api")
    app.include_router(payroll.router, prefix="/api")
    app.include_router(payroll.download_router)

    logging.getLogger(__name__).info("application_started")
    return app


app = create_app()

