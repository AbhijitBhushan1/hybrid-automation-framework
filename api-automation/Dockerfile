
# syntax=docker/dockerfile:1

FROM python:3.14-slim

WORKDIR /app

COPY pyproject.toml .
COPY src/ ./src/

RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip install -e ".[dev]"

COPY . .
