FROM python:3.12-slim

WORKDIR /app

# psycopg2-binary ships its own bundled libpq — no apt-get needed
# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY src/ ./src/
COPY tests/ ./tests/
COPY scripts/ ./scripts/
COPY alembic/ ./alembic/
COPY alembic.ini .

EXPOSE 8000

# Start uvicorn
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
