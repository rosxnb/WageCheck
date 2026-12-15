# The web app is built first, so the final image has no Node.js in it.
FROM node:26-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web ./
RUN npm run build

FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /bin/
WORKDIR /app
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1
# Dependencies are installed before the code is copied, so a code change does not reinstall them.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable
COPY --from=web /web/dist ./web

RUN useradd --create-home app && mkdir /data && chown app /data
USER app
VOLUME /data
ENV WAGECHECK_DB=/data/decisions.db WAGECHECK_WEB=/app/web PATH="/app/.venv/bin:$PATH"
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8000\")}/api/health')"]
# 0.0.0.0 is inside the container only. compose.yaml publishes the port on this machine alone.
# The port is 8000 unless the host sets PORT, as Render does.
CMD ["wagecheck", "serve", "--host", "0.0.0.0"]
