from unittest.mock import MagicMock

import pytest

from app.db import dependencies


def test_get_db_yields_session(monkeypatch):
    session = MagicMock()

    monkeypatch.setattr(
        dependencies,
        "SessionLocal",
        lambda: session,
    )

    generator = dependencies.get_db()

    result = next(generator)

    assert result is session
    session.close.assert_not_called()

    with pytest.raises(StopIteration):
        next(generator)

    session.close.assert_called_once()


def test_get_db_closes_session_on_exception(monkeypatch):
    session = MagicMock()

    monkeypatch.setattr(
        dependencies,
        "SessionLocal",
        lambda: session,
    )

    generator = dependencies.get_db()

    result = next(generator)

    assert result is session

    with pytest.raises(RuntimeError, match="Database error"):
        generator.throw(RuntimeError("Database error"))

    session.close.assert_called_once()
