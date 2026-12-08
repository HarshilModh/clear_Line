# Hosted demo: the web app and API in one container, replaying recorded model answers.
# It never calls the model and holds no API key.

FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.9.18 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 PATH="/app/.venv/bin:$PATH" \
    LLM_MODE=replay PYTHONUNBUFFERED=1
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev
COPY . .
COPY --from=web /web/dist ./web/dist

# Start already run, so the first screen shows results. Data resets on every restart.
CMD ["sh", "-c", "python -m clearline.pipeline --fresh && exec uvicorn api:app --host 0.0.0.0 --port ${PORT:-8000}"]
