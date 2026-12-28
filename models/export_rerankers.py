"""Export the reranker candidates of plan M10 (ready-made, or `distill-N` from the
Kaggle run of `distill_reranker.py` with seed N) to ONNX fp32 and int8 with `export_onnx.export`. Weights are quantized per channel: on dev, per
tensor (as the served bge-reranker-v2-m3) cost lupe 0.05 of Hit@1.

Usage: uv run --group embed --group ingest python models/export_rerankers.py NAME
Writes `models/onnx/<NAME>/<fp32|int8>/`. The run fails when fp32 differs from
torch; the int8 gap is printed, because the benchmark measures its effect.
"""

import hashlib
import shutil
import sys
from pathlib import Path

import numpy as np
from export_onnx import MAX_SCORE_DELTA, OUT, QUERY, TEXTS, export
from sentence_transformers import CrossEncoder

from luatgt.ingest.fetch import utf8_stdio
from luatgt.retrieval.rerank import OnnxReranker

MODELS = {
    "mminilm": (
        "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
        "1427fd652930e4ba29e8149678df786c240d8825",
    ),
    "horizon": (
        "Horizon-Labs/multilingual-reranker-small",
        "71cee4be46041e0d204350b57189e5903fe735e1",
    ),
    "lupe": (
        "syntriq/lupe-multilingual-reranker-small",
        "b61c95d623db5627c7839911f91b2c9542871de7",
    ),
    "phoranker": ("itdainb/PhoRanker", "cb3e1f155e71896fb7f6f1e0efbdab0e83e88f10"),
}

TRAINED = Path("data/processed/rerank/kaggle/out")


def source(name: str) -> tuple[str, str]:
    """Model id and revision. A trained model has no Hub revision: the hash of its
    weights stands in, so the score caches never mix two training runs."""
    if not name.startswith("distill-"):
        return MODELS[name]
    folder = TRAINED / f"seed-{name.removeprefix('distill-')}"
    weights = (folder / "model.safetensors").read_bytes()
    return folder.as_posix(), hashlib.sha256(weights).hexdigest()[:40]


def main() -> int:
    utf8_stdio()
    name = sys.argv[1]
    model_id, revision = source(name)
    root = OUT / name
    if root.exists():
        print(f"{root} exists; delete it to export again")
        return 1
    staged = root.with_name(name + ".staging")
    shutil.rmtree(staged, ignore_errors=True)
    export(model_id, revision, True, staged, per_channel=True)
    torch_model = CrossEncoder(model_id, revision=revision, max_length=256)
    logits = torch_model.predict(
        [(QUERY, t) for t in TEXTS], activation_fn=lambda x: x, batch_size=1
    )
    want = 1 / (1 + np.exp(-np.asarray(logits).reshape(-1)))
    for precision in ("fp32", "int8"):
        got = np.array(OnnxReranker(staged / precision, 256).score(QUERY, TEXTS))
        delta = float(np.abs(got - want).max())
        print(f"{name} {precision}: max |Δscore| {delta:.4f} {got.round(4)}")
        if precision == "fp32" and not delta <= MAX_SCORE_DELTA["fp32"]:
            print(f"{staged}: fp32 differs from torch; not published")
            return 1
    staged.rename(root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
