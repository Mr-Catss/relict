FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir .

VOLUME ["/app/data"]
ENV DB_PATH=/app/data/relict.db \
    MEDIA_DIR=/app/data/media

RUN useradd --create-home --uid 1000 relict && chown -R relict:relict /app
USER relict

CMD ["python", "-m", "relict"]
