FROM python:3.11-slim
WORKDIR /app

# Copy application code first
COPY pyproject.toml /app/pyproject.toml
COPY marketing_os /app/marketing_os
COPY docs /app/docs

# Install dependencies
RUN pip install --upgrade pip --no-cache-dir && \
    pip install --no-cache-dir ".[postgres]"

# Run as non-root user
RUN adduser --disabled-password --gecos '' appuser && \
    chown -R appuser /app
USER appuser

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:4000/health')" || exit 1

EXPOSE 4000

CMD ["sh", "-c", "uvicorn marketing_os.server:app --host 0.0.0.0 --port ${PORT:-4000}"]
