# The violation-record vectors the agent and /mcp match behaviors with, as a
# data-only image next to the models: without them every cold start encodes
# 2,303 records on CPU (minutes). The file name is the hash of the embedder
# and every record text (`encode_cached`), so vectors of other records are
# never read; after the records change, push a new tag and pin its digest.
# Build from the repo root (infra/README.md, step 2b):
#   docker build -f models/match.Dockerfile -t <tag> data/processed/e
FROM scratch
COPY 56ae4bf15d8e0bebc0d162e61a0c9fe9b40e59edf5f26e0fcd73eaaf69e99657.npy /match/
