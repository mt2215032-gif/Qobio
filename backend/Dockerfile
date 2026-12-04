# Qubico API. Applies the SQL migrations, then serves FastAPI with uvicorn.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY alembic.ini ./
COPY app ./app
COPY db ./db

RUN useradd --create-home --uid 10001 qubico && mkdir -p /data/uploads && chown -R qubico /data
USER qubico

ENV STORAGE_DIR=/data/uploads
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'"]
