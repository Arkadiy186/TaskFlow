import asyncio
import logging
from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from starlette.requests import Request

from app.config import Settings
from app.logging import configure_logging
from app.main import (
    app,
    health,
    integrity_error_handler,
    lifespan,
    unexpected_error_handler,
)


@pytest.mark.parametrize("level", ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
def test_log_level_is_configured_from_environment(monkeypatch, level):
    monkeypatch.setenv("LOG_LEVEL", level)
    logger = logging.getLogger("app")
    previous_level = logger.level

    try:
        configure_logging(Settings().log_level)
        assert logger.level == getattr(logging, level)
    finally:
        logger.setLevel(previous_level)


def test_lifespan_logs_start_and_stop():
    async def run_lifespan():
        async with lifespan(app):
            pass

    with patch("app.main.logger") as logger:
        asyncio.run(run_lifespan())

    assert logger.info.call_count == 2


def test_integrity_error_logs_warning():
    request = Request(
        {"type": "http", "method": "POST", "path": "/v1/projects", "headers": []}
    )
    original_error = Exception("duplicate")
    original_error.sqlstate = "23505"
    error = IntegrityError("INSERT", {}, original_error)

    with patch("app.main.logger") as logger:
        response = asyncio.run(integrity_error_handler(request, error))

    assert response.status_code == 409
    logger.warning.assert_called_once()


def test_unexpected_error_logs_error():
    request = Request(
        {"type": "http", "method": "GET", "path": "/v1/tasks", "headers": []}
    )

    with patch("app.main.logger") as logger:
        response = asyncio.run(
            unexpected_error_handler(request, RuntimeError("failed"))
        )

    assert response.status_code == 500
    logger.error.assert_called_once()


def test_health_logs_debug_and_critical():
    db = Mock()
    db.execute.side_effect = RuntimeError("connection failed")

    with patch("app.main.logger") as logger, pytest.raises(HTTPException):
        health(db)

    logger.debug.assert_called_once()
    logger.critical.assert_called_once()
