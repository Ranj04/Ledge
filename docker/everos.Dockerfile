# Self-hosted EverOS.
#
# EverMind publishes no container image, so this is a thin wrapper around the
# documented pip install. Checked against https://github.com/EverMind-AI/EverOS
# on 2026-08-07:
#
#     pip install everos
#     everos init            # writes a .env template
#     everos server start    # FastAPI on 127.0.0.1:8000
#     GET /health -> {"status": "ok"}
#
# Memories are Markdown on disk under $EVEROS_ROOT, with SQLite and LanceDB
# indexes beside them. That directory is a volume so a container restart does
# not wipe the demo's memory.

FROM python:3.12-slim

# Pinned so a rebuild cannot silently pick up a different server. 1.8.0 was the
# current release on 2026-12-14; bump it deliberately.
# VERIFY-WITH-CREDENTIALS: LanceDB pulls native wheels; if the install fails on the
# venue machine, `apt-get install -y build-essential` here and rebuild.
RUN pip install --no-cache-dir everos==1.8.0

# EverOS reads its memory root from EVEROS_ROOT (default ~/.everos).
ENV EVEROS_ROOT=/data/everos
WORKDIR /app

# Run unprivileged. A fresh named volume mounted at /data/everos inherits this
# directory's owner.
RUN useradd --system --uid 10001 --create-home everos \
    && mkdir -p /data/everos \
    && chown everos /data/everos /app
USER everos

# Bind to all interfaces so the compose network can reach it. The container
# keeps EverOS on its own default port 8000; compose maps it to 127.0.0.1:8077
# on the host, because OUR service already owns host port 8000.
#
# `everos server start` refuses to run until `everos init` has written
# everos.toml under the root, so a fresh volume is initialised on first start.
# Checked against everos 1.8.0 on 2026-12-14: --host/--port are accepted.
EXPOSE 8000
CMD ["sh", "-c", "test -f \"$EVEROS_ROOT/everos.toml\" || everos init --root \"$EVEROS_ROOT\"; exec everos server start --host 0.0.0.0 --port 8000"]
