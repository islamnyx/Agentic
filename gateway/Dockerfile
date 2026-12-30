FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1


COPY pyproject.toml requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY gateway /app/gateway
COPY alembic /app/alembic
COPY alembic.ini ./

CMD ["uvicorn", "gateway.main:app", "--host", "0.0.0.0", "--port", "8000"]
