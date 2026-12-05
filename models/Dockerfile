# The ONNX int8 models as a data-only image (plan M6b #3, revised
# 2026-12-05): pushed once to GHCR from the machine that exported them; the
# API Dockerfile copies them from it pinned by digest, so CI never needs the
# gitignored files. Build from the repo root:
#   docker build -f models/Dockerfile -t ghcr.io/tientien01/luat-phap-vn-models:int8-v1 .
FROM scratch
COPY models/onnx/bge-m3/int8 /bge-m3/int8
COPY models/onnx/bge-reranker-v2-m3/int8 /bge-reranker-v2-m3/int8
