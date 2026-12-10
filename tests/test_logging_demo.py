import asyncio
import logging
from io import StringIO

import pytest

from starlette.requests import Request
from starlette.responses import Response

from app.logging_demo import main
from app.main import log_request


@pytest.fixture
def log_output():
    output = StringIO()
    handler = logging.StreamHandler(output)
    handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    logger = logging.getLogger("app")
    logger.addHandler(handler)
    yield output
    logger.removeHandler(handler)


def test_demo_emits_all_levels(log_output):
    logger = logging.getLogger("app")
    previous_level = logger.level

    try:
        main()
    finally:
        logger.setLevel(previous_level)

    for level, message in (
        ("DEBUG", "Debug message"),
        ("INFO", "Info message"),
        ("WARNING", "Warning message"),
        ("ERROR", "Error message"),
        ("CRITICAL", "Critical message"),
    ):
        assert f"{level} {message}" in log_output.getvalue()


def test_request_logs_status(log_output):
    request = Request(
        {"type": "http", "method": "GET", "path": "/health", "headers": []}
    )

    async def call_next(request):
        return Response(status_code=200)

    response = asyncio.run(log_request(request, call_next))

    assert response.status_code == 200
    assert "HTTP GET /health 200" in log_output.getvalue()
