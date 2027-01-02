# The fast path's reranker (decision 0007) as a data-only image beside the one of
# models/Dockerfile, so the larger models are not pushed again. Build from the repo root:
#   docker build -f models/lupe.Dockerfile -t ghcr.io/tientien01/luat-phap-vn-models:lupe-int8-v1 .
FROM scratch
COPY models/onnx/lupe/int8 /lupe/int8
