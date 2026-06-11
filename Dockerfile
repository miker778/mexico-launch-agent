FROM python:3.12-slim

WORKDIR /app

# Install uv for fast dependency resolution
RUN pip install --no-cache-dir uv

# Copy dependency manifests first for layer caching
COPY pyproject.toml uv.lock ./

# Install dependencies into the system Python (no virtualenv needed in container)
RUN uv pip install --system --no-cache -r pyproject.toml

# Copy application code
COPY agents/ ./agents/
COPY app/ ./app/

# Cloud Run sets PORT=8080; our app reads PORT from env
ENV PORT=8080

# K_SERVICE is set automatically by Cloud Run — DATA_DIR logic in tools.py uses it
# to route to /tmp/data instead of the project root

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
