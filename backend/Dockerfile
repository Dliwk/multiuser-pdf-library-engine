FROM python:3.13-slim

ARG UID=1000

RUN useradd -u ${UID} -m app

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

COPY pyproject.toml ./
RUN uv pip install --system -r pyproject.toml

COPY app ./app

RUN mkdir -p /app/storage && chown -R app /app/storage

USER app
