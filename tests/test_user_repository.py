from unittest.mock import MagicMock

from app.repositories.user import lock_admin_changes


def test_lock_admin_changes_executes_postgresql_lock():
    db = MagicMock()

    bind = MagicMock()
    bind.dialect.name = "postgresql"
    db.get_bind.return_value = bind

    lock_admin_changes(db)

    db.execute.assert_called_once()

    statement = db.execute.call_args.args[0]

    assert str(statement) == "SELECT pg_advisory_xact_lock(74201931)"
