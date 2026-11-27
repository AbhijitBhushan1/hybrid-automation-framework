import pytest
from unittest.mock import MagicMock, patch

from api_framework.database.database_manager import DatabaseManager


def test_database_manager_requires_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValueError, match="DATABASE_URL"):
        DatabaseManager()


@patch("api_framework.database.database_manager.create_engine")
def test_database_manager_creates_pooled_engine(mock_create_engine):
    manager = DatabaseManager(
        database_url="postgresql+psycopg://user:pass@localhost:5432/test_db",
        pool_size=4,
        max_overflow=8,
        pool_timeout=20,
    )

    mock_create_engine.assert_called_once_with(
        "postgresql+psycopg://user:pass@localhost:5432/test_db",
        pool_pre_ping=True,
        pool_size=4,
        max_overflow=8,
        pool_timeout=20,
    )
    assert manager.engine is mock_create_engine.return_value


@patch("api_framework.database.database_manager.create_engine")
def test_database_manager_fetch_all_returns_dict_rows(mock_create_engine):
    row_1 = {"id": 1, "email": "one@example.com"}
    row_2 = {"id": 2, "email": "two@example.com"}

    result = MagicMock()
    result.mappings.return_value.all.return_value = [row_1, row_2]

    connection = MagicMock()
    connection.__enter__.return_value.execute.return_value = result
    mock_create_engine.return_value.connect.return_value = connection

    manager = DatabaseManager(database_url="sqlite:///unused.db")
    rows = manager.fetch_all(
        "SELECT id, email FROM users WHERE id > :minimum_id",
        {"minimum_id": 0},
    )

    assert rows == [row_1, row_2]
    connection.__enter__.return_value.execute.assert_called_once()


@patch("api_framework.database.database_manager.create_engine")
def test_database_manager_is_available_returns_true(mock_create_engine):
    connection = MagicMock()
    connection.__enter__.return_value.execute.return_value = MagicMock()
    mock_create_engine.return_value.connect.return_value = connection

    manager = DatabaseManager(database_url="sqlite:///unused.db")

    assert manager.is_available() is True


@patch("api_framework.database.database_manager.create_engine")
def test_database_manager_is_available_returns_false_on_error(mock_create_engine):
    mock_create_engine.return_value.connect.side_effect = RuntimeError("DB unavailable")

    manager = DatabaseManager(database_url="sqlite:///unused.db")

    assert manager.is_available() is False


@patch("api_framework.database.database_manager.create_engine")
def test_database_manager_close_disposes_engine(mock_create_engine):
    manager = DatabaseManager(database_url="sqlite:///unused.db")

    manager.close()

    manager.engine.dispose.assert_called_once()


def test_database_manager_rejects_empty_query():
    with patch("api_framework.database.database_manager.create_engine"):
        manager = DatabaseManager(database_url="sqlite:///unused.db")

    with pytest.raises(ValueError, match="SQL query cannot be empty"):
        manager.fetch_all("   ")


@patch("api_framework.database.database_manager.create_engine")
def test_database_manager_execute_write_returns_affected_rows(mock_create_engine):
    connection = MagicMock()
    result = MagicMock()
    result.rowcount = 2

    connection.__enter__.return_value.execute.return_value = result
    mock_create_engine.return_value.begin.return_value = connection

    manager = DatabaseManager(database_url="sqlite:///unused.db")

    rows_affected = manager.execute_write(
        "UPDATE users SET active = :active WHERE id > :user_id",
        {"active": True, "user_id": 10},
    )

    assert rows_affected == 2


@patch("api_framework.database.database_manager.create_engine")
def test_database_manager_execute_write_rejects_empty_query(mock_create_engine):
    manager = DatabaseManager(database_url="sqlite:///unused.db")

    with pytest.raises(ValueError, match="can not be empty"):
        manager.execute_write("   ")


@patch("api_framework.database.database_manager.create_engine")
def test_database_manager_execute_write_propagates_error(mock_create_engine):
    connection = MagicMock()
    connection.__enter__.return_value.execute.side_effect = RuntimeError(
        "Write failed"
    )
    mock_create_engine.return_value.begin.return_value = connection

    manager = DatabaseManager(database_url="sqlite:///unused.db")

    with pytest.raises(RuntimeError, match="Write failed"):
        manager.execute_write("UPDATE users SET active = TRUE")
