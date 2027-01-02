# API image (SPEC §8.6): runtime dependencies only (no torch, no dev/eval
# groups) plus the ONNX int8 models the API serves (plan M6a step 2).
FROM ghcr.io/astral-sh/uv:0.12 AS uv
# models/Dockerfile, pinned by digest: changed bytes mean a different digest
FROM ghcr.io/tientien01/luat-phap-vn-models@sha256:ba572db47541e0da089a26d9c08af3276fb8fe1aa37d0e19b88e85aa232edabf AS models
# models/lupe.Dockerfile: the fast path's small reranker (decision 0007)
FROM ghcr.io/tientien01/luat-phap-vn-models@sha256:eca37bc0b47d1785bbef82b01e5313103746b912954bbca58776df1e13f05c90 AS lupe
# models/match.Dockerfile: violation-record vectors for the agent and /mcp
FROM ghcr.io/tientien01/luat-phap-vn-models@sha256:d1e36a67d54cf61436a26f31a9eb2aa2d183646bda71b6fbcd442a79c87146c7 AS match

FROM python:3.12-slim AS build
COPY --from=uv /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock .python-version README.md ./
RUN uv sync --frozen --no-default-groups --no-install-project
COPY src ./src
RUN uv sync --frozen --no-default-groups --no-editable

FROM python:3.12-slim
WORKDIR /app
RUN useradd --create-home --uid 10001 app
COPY --from=build /app/.venv /app/.venv
COPY --from=models /bge-m3/int8 models/onnx/bge-m3/int8
COPY --from=models /bge-reranker-v2-m3/int8 models/onnx/bge-reranker-v2-m3/int8
COPY --from=lupe /lupe/int8 models/onnx/lupe/int8
# writable: when the records changed since the export, the API encodes and saves
COPY --from=match --chown=app:app /match data/processed/e
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1
USER app
EXPOSE 8000
CMD ["uvicorn", "luatgt.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
