FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml /app/pyproject.toml
COPY marketing_os /app/marketing_os

RUN pip install --upgrade pip && \
    pip install .

# Pass SENDGRID_API_KEY at runtime: docker run -e SENDGRID_API_KEY=... 
# Never hardcode secrets in the Dockerfile

EXPOSE $PORT

CMD ["uvicorn", "marketing_os.server:app", "--host", "0.0.0.0", "--port", "$PORT"]
