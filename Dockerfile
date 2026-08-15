FROM node:22-bookworm-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install --no-install-recommends -y bubblewrap python3 python3-pip ca-certificates \
    && npm install --global @openai/codex \
    && useradd --create-home --shell /bin/bash app \
    && mkdir -p /app/data /home/app/.codex \
    && chown -R app:app /app /home/app \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml ./
COPY src ./src
RUN python3 -m pip install --no-cache-dir --break-system-packages .

COPY --chown=app:app .codex/skills /home/app/.codex/skills

ENV HOME=/home/app \
    CODEX_HOME=/home/app/.codex

RUN chown -R app:app /app
USER app
