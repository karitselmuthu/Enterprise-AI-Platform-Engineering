FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/shared/src:/app/reference-app/src:/app/phases/04-state-agent-memory/src

WORKDIR /app

RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir pydantic>=2.7.0 boto3>=1.34.0 fastapi>=0.111.0 uvicorn>=0.30.0 pyyaml>=6.0.1

COPY shared/src /app/shared/src
COPY reference-app/src /app/reference-app/src
COPY phases/04-state-agent-memory/config /app/phases/04-state-agent-memory/config
COPY phases/04-state-agent-memory/src /app/phases/04-state-agent-memory/src

RUN groupadd --system appuser && useradd --system --gid appuser --home-dir /app appuser \
    && mkdir -p /app/phases/04-state-agent-memory/.state \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8004

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8004/health')"

CMD ["uvicorn", "application.main:app", "--host", "0.0.0.0", "--port", "8004"]
