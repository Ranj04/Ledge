# MemoryLedger service. Serves the API and the built SPA from one origin.
#
# The SPA is built in a separate stage so the runtime image needs no node.
# Running the app on the host with `python -m app` is equally fine; this exists
# so `docker compose up` brings up the whole thing including EverOS.
#
# The container binds 0.0.0.0, so the service refuses to start unless API_KEYS
# is set (DECISIONS.md D51). Pass it through .env; see .env.example.

FROM node:20-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
# npm ci only: a lockfile that has drifted from package.json must fail the
# build, not quietly resolve fresh versions.
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.15-slim
WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Pre-warm the BPE table at build time, into a fixed directory the non-root
# user can read. Without this the first request in a network-restricted
# container 500s inside tiktoken, not inside our code.
ENV TIKTOKEN_CACHE_DIR=/app/.tiktoken
RUN python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')"

COPY app/ ./app/
COPY ablation/ ./ablation/
COPY seed/ ./seed/
COPY scripts/ ./scripts/
# migrations/ is read by app/telemetry/migrate.py at startup and sql/ by the
# DuckDB backend; without them the ledger starts with no tables.
COPY migrations/ ./migrations/
COPY sql/ ./sql/
COPY data/seed/ ./data/seed/
COPY --from=web /web/dist ./web/dist

# Run unprivileged. /data is the compose volume for the ledger; creating it
# here owned by the app user means a fresh named volume inherits that owner.
RUN useradd --system --uid 10001 --home-dir /app app \
    && mkdir -p /data \
    && chown app /data
USER app

# Reachable from outside the container, which is exactly what makes API_KEYS
# mandatory here. The ledger lives on /data, the only writable path.
ENV HOST=0.0.0.0 \
    PORT=8000 \
    SQLITE_PATH=/data/ledger.db \
    DUCKDB_PATH=/data/ledger.duckdb
EXPOSE 8000
CMD ["python", "-m", "app"]
