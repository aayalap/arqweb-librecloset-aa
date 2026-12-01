
FROM python:3.12-slim AS builder

WORKDIR /build

COPY requirements.txt .

RUN pip install --no-cache-dir \
    --prefix=/install \
    -r requirements.txt


FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY --from=builder /install /usr/local

RUN groupadd --gid 10001 authsvc \
    && useradd --uid 10001 \
       --gid 10001 \
       --no-create-home authsvc \
    && mkdir -p /data \
    && chown authsvc:authsvc /data

COPY --chown=authsvc:authsvc app/ ./app/

USER authsvc

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s \
    --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)"

CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", "--port", "8000"]
