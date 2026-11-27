
from pathlib import Path

import pytest
import os


from api_framework.core.api_client import ApiClient
from api_framework.utils.config_loader import load_config
from api_framework.validators.json_schema_validator import (
    JsonSchemaValidator
)
from api_framework.database.database_manager import DatabaseManager


# Project-level schema path
SCHEMA_PATH = (
    Path(__file__).resolve().parents[1]
    / "test-data"
    / "schemas"
    / "users_schema.json"
)


@pytest.fixture(scope="session")
def config(request):

    environment = request.config.getoption("--env")
    print(f"\nRunning tests against environment: {environment.upper()}")


    return load_config(environment)


@pytest.fixture
def api_client(config):

    client = ApiClient(
        base_url=config["base_url"],
        timeout=config["timeout"],
        headers=config["headers"],
        retry_config=config.get("retry", {})
    )

    yield client

    client.close()


@pytest.fixture(scope="session")
def users_schema_validator():
    return JsonSchemaValidator(SCHEMA_PATH)

def pytest_addoption(parser):
    parser.addoption(
        "--env",
        action="store",
        default="qa",
        choices=["qa", "staging"],
        help="Environment to run tests against"
    )
    
    parser.addoption(
    "--allow-prod-write",
    action="store_true",
    default=False,
    help="Allow write-operation tests in production"
)

def pytest_collection_modifyitems(config, items):

    environment = config.getoption("--env")
    allow_prod_write = config.getoption("--allow-prod-write")

    if environment != "prod" or allow_prod_write:
        return

    skip_write = pytest.mark.skip(
        reason="Write-operation tests are disabled in production"
    )

    for item in items:
        if "write" in item.keywords:
            item.add_marker(skip_write)

@pytest.fixture(scope="session")
def db_manager():
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        pytest.skip("DATABASE_URL is not configured")

    manager = DatabaseManager(database_url=database_url)

    yield manager

    manager.close()
