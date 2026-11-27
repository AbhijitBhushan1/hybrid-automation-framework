import os
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine


class DatabaseManager:
    """
    SQLAlchemy database utility.

    Example DATABASE_URL:
    postgresql+psycopg://user:password@localhost:5432/app_db
    """

    def __init__(
        self,
        database_url: str | None = None,
        pool_size: int = 5,
        max_overflow: int = 10,
        pool_timeout: int = 30,
    ) -> None:
        resolved_url = database_url or os.getenv("DATABASE_URL")
        if not resolved_url:
            raise ValueError(
                "Database URL is missing. Set the DATABASE_URL environment variable."
            )

        if pool_size < 1:
            raise ValueError("pool_size must be at least 1")
        if max_overflow < 0:
            raise ValueError("max_overflow cannot be negative")
        if pool_timeout <= 0:
            raise ValueError("pool_timeout must be greater than 0")

        self.engine: Engine = create_engine(
            resolved_url,
            pool_pre_ping=True,
            pool_size=pool_size,
            max_overflow=max_overflow,
            pool_timeout=pool_timeout,
        )

    def is_available(self) -> bool:
        """Return True when the database accepts a simple query."""
        try:
            with self.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return True
        except Exception:
            return False

    def fetch_all(
        self,
        query: str,
        params: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Execute a parameterized read query and return rows as dictionaries."""
        if not query or not query.strip():
            raise ValueError("SQL query cannot be empty")

        with self.engine.connect() as connection:
            result = connection.execute(text(query), params or {})
            return [dict(row) for row in result.mappings().all()]
    
    def execute_write(
        self,
        query:str,
        params:dict[str,Any] | None=None  
    )->int:
        """Execute a write query inside a transaction and return affected rows."""
        
        if not query or not query.strip():
            raise ValueError("Sql query can not be empty")
        
        with self.engine.begin() as connection:
            result=connection.execute(text(query),params or {})
            return result.rowcount
            
            
        

    def close(self) -> None:
        """Dispose the connection pool."""
        self.engine.dispose()
