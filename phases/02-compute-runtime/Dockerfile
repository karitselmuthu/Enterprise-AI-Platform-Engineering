FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/shared/src:/app/reference-app/src:/app/phases/02-compute-runtime/src

WORKDIR /app

RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir pydantic>=2.7.0 fastapi>=0.111.0 uvicorn>=0.30.0 pyyaml>=6.0.1

COPY shared/src /app/shared/src
COPY reference-app/src /app/reference-app/src
COPY phases/02-compute-runtime/config /app/phases/02-compute-runtime/config
COPY phases/02-compute-runtime/src /app/phases/02-compute-runtime/src

RUN groupadd --system appuser && useradd --system --gid appuser --home-dir /app appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8002

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8002/health')"

CMD ["uvicorn", "application.main:app", "--host", "0.0.0.0", "--port", "8002"]
