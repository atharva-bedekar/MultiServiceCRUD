# syntax=docker/dockerfile:1
# One image per service: docker build --build-arg SERVICE=users -t users .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

RUN useradd --create-home --uid 10001 appuser
USER appuser

# Selects which app module uvicorn serves: app.<SERVICE>:app
ARG SERVICE
ENV SERVICE=${SERVICE}

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)"

CMD ["sh", "-c", "exec uvicorn app.${SERVICE}:app --host 0.0.0.0 --port 8000"]
