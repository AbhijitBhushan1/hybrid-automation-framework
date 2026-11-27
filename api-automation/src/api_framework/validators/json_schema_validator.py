
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


class JsonSchemaValidator:

    def __init__(self, schema_path: str | Path):

        self.schema_path = Path(schema_path)

        with self.schema_path.open(encoding="utf-8") as file:
            schema = json.load(file)

        Draft202012Validator.check_schema(schema)

        self.validator = Draft202012Validator(
            schema,
            format_checker=FormatChecker()
        )

    def validate(self, instance: Any) -> list[str]:

        errors = sorted(
            self.validator.iter_errors(instance),
            key=lambda error: tuple(
                str(part) for part in error.absolute_path
            )
        )

        return [
            (
                f"Path: {list(error.absolute_path)} | "
                f"Rule: {error.validator} | "
                "Validation failed"
            )
            for error in errors
        ]
