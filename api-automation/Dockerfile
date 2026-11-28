FROM python:3.14-slim
WORKDIR /app
COPY pyproject.toml .
COPY src/ ./src/
RUN python -m pip install --no-cache-dir -e ".[dev]"
COPY . .