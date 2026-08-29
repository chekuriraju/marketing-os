FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml /app/pyproject.toml
COPY marketing_os /app/marketing_os
COPY docs /app/docs

RUN pip install --upgrade pip && \
    pip install .

# Pass SENDGRID_API_KEY at runtime: docker run -e SENDGRID_API_KEY=... 
# Never hardcode secrets in the Dockerfile

EXPOSE 4000

# Use shell to expand $PORT environment variable
CMD ["sh", "-c", "uvicorn marketing_os.server:app --host 0.0.0.0 --port ${PORT:-4000}"]
