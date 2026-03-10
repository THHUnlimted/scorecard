FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy dependency spec first for layer caching
COPY pyproject.toml .
RUN pip install --no-cache-dir .

# Copy application code (not tests)
COPY app/ app/
COPY alembic/ alembic/
COPY alembic.ini .
COPY data/ data/
COPY scripts/ scripts/
RUN mkdir -p storage/letters

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
