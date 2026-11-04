from unittest.mock import Mock

import pytest
from fastapi import HTTPException

from app.main import health


def test_health_returns_ok_when_database_responds():
    db = Mock()

    assert health(db) == {"status": "ok"}
    db.execute.assert_called_once()


def test_health_returns_503_when_database_fails():
    db = Mock()
    db.execute.side_effect = RuntimeError("connection failed")

    with pytest.raises(HTTPException) as exc_info:
        health(db)

    assert exc_info.value.status_code == 503
