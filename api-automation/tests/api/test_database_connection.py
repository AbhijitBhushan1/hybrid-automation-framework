
import os
import pytest

from api_framework.database.database_manager import DatabaseManager


def test_database_connection(db_manager):
      result = db_manager.fetch_all("SELECT 1 AS result")
  
      assert result == [{"result": 1}]

