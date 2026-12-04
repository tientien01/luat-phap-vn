"""Export bge-m3 and bge-reranker-v2-m3 to ONNX fp32, quantize to int8 (SPEC §8.1).

Writes `models/onnx/<model>/<fp32|int8>/` with `model.onnx` (+ external
data for fp32), `tokenizer.json` and `export.json`, then checks each ONNX
model against the torch model on a few Vietnamese texts.

Usage: uv run --group embed --group ingest python models/export_onnx.py
Set TMP/TEMP to a roomy drive first: the fp32 export holds ~2 GB per model.
"""

import json
import sys
from pathlib import Path

import numpy as np
import torch
from onnxruntime.quantization import QuantType, quantize_dynamic
from transformers import (
    AutoModel,
    AutoModelForSequenceClassification,
    AutoTokenizer,
)

from luatgt.retrieval.embed import BgeM3Embedder, OnnxEmbedder
from luatgt.retrieval.rerank import BgeReranker, OnnxReranker

OUT = Path("models/onnx")
TEXTS = [
    "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông",
    "Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng đối với xe mô tô, xe gắn máy",
    "Tước quyền sử dụng giấy phép lái xe từ 01 tháng đến 03 tháng",
]
QUERY = "Xe máy vượt đèn đỏ bị phạt bao nhiêu tiền?"


def export(model_id: str, revision: str, reranker: bool) -> Path:
    root = OUT / model_id.split("/")[1]
    fp32, int8 = root / "fp32", root / "int8"
    tok = AutoTokenizer.from_pretrained(model_id, revision=revision)
    cls = AutoModelForSequenceClassification if reranker else AutoModel
    model = cls.from_pretrained(model_id, revision=revision).eval()
    enc = tok([QUERY] * 2, TEXTS[:2], padding=True, return_tensors="pt")
    fp32.mkdir(parents=True, exist_ok=True)
    output = "logits" if reranker else "last_hidden_state"

    class Wrapped(torch.nn.Module):  # transformers 5 forward takes keywords only
        def __init__(self) -> None:
            super().__init__()
            self.inner = model

        def forward(self, ids: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
            return self.inner(input_ids=ids, attention_mask=mask)[0]

    with torch.no_grad():
        torch.onnx.export(
            Wrapped().eval(),
            (enc["input_ids"], enc["attention_mask"]),
            str(fp32 / "model.onnx"),
            input_names=["input_ids", "attention_mask"],
            output_names=[output],
            dynamic_axes={
                "input_ids": {0: "batch", 1: "seq"},
                "attention_mask": {0: "batch", 1: "seq"},
                output: {0: "batch"} if reranker else {0: "batch", 1: "seq"},
            },
            opset_version=17,
            dynamo=False,
        )
    int8.mkdir(parents=True, exist_ok=True)
    quantize_dynamic(
        fp32 / "model.onnx", int8 / "model.onnx", weight_type=QuantType.QInt8
    )
    for precision, d in (("fp32", fp32), ("int8", int8)):
        tok.backend_tokenizer.save(str(d / "tokenizer.json"))
        meta = {"model": model_id, "revision": revision, "precision": precision}
        (d / "export.json").write_text(json.dumps(meta), encoding="utf-8")
    return root


def check(root: Path, reranker: bool) -> None:
    """Self-check: ONNX vs the torch class the eval runs used."""
    if reranker:
        want = np.array(BgeReranker().score(QUERY, TEXTS))
        for p in ("fp32", "int8"):
            got = np.array(OnnxReranker(root / p).score(QUERY, TEXTS))
            print(f"{root.name} {p}: max |Δscore| {np.abs(got - want).max():.4f}")
    else:
        want = BgeM3Embedder().encode(TEXTS)
        for p in ("fp32", "int8"):
            got = OnnxEmbedder(root / p).encode(TEXTS)
            cos = (got * want).sum(axis=1)
            print(f"{root.name} {p}: min cosine to torch {cos.min():.4f}")


def main() -> int:
    for model_id, revision, reranker in (
        (BgeM3Embedder.MODEL, BgeM3Embedder.REVISION, False),
        (BgeReranker.MODEL, BgeReranker.REVISION, True),
    ):
        root = export(model_id, revision, reranker)
        check(root, reranker)
        for d in root.iterdir():
            size = sum(f.stat().st_size for f in d.iterdir()) / 2**20
            print(f"{d}: {size:,.0f} MiB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
