"""Export bge-m3 and bge-reranker-v2-m3 to ONNX fp32, quantize to int8 (SPEC §8.1).

Writes `models/onnx/<model>/<fp32|int8>/` with `model.onnx` (+ external
data for fp32), `tokenizer.json` and `export.json`, then checks each ONNX
model against the torch model on a few Vietnamese texts.

Usage: uv run --group embed --group ingest python models/export_onnx.py [--force]
Exports are built in `<model>.staging/`, checked against torch, then
swapped in; an existing export is kept unless --force.
Set TMP/TEMP to a roomy drive first: the fp32 export holds ~2 GB per model.
"""

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import torch
from huggingface_hub import hf_hub_download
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


def export(
    model_id: str,
    revision: str,
    reranker: bool,
    root: Path,
    per_channel: bool = False,
) -> Path:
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
        fp32 / "model.onnx",
        int8 / "model.onnx",
        weight_type=QuantType.QInt8,
        per_channel=per_channel,
    )
    label = "int8-pc" if per_channel else "int8"  # in the score cache keys
    for precision, d in (("fp32", fp32), (label, int8)):
        fast = getattr(tok, "backend_tokenizer", None)
        if fast is None:  # PhoBERT's tokenizer is Python only: the published file
            source = hf_hub_download(model_id, "tokenizer.json", revision=revision)
            shutil.copyfile(source, d / "tokenizer.json")
        else:
            fast.save(str(d / "tokenizer.json"))
        meta = {"model": model_id, "revision": revision, "precision": precision}
        (d / "export.json").write_text(json.dumps(meta), encoding="utf-8")
    return root


# parity bars vs torch; int8 bars sit above the first export's 0.984 / 0.104
MIN_COSINE = {"fp32": 0.999, "int8": 0.95}
MAX_SCORE_DELTA = {"fp32": 0.01, "int8": 0.2}


def check(root: Path, reranker: bool) -> bool:
    """Self-check: ONNX vs the torch class the eval runs used."""
    ok = True
    for p in ("fp32", "int8"):
        if reranker:
            want = np.array(BgeReranker().score(QUERY, TEXTS))
            got = np.array(OnnxReranker(root / p).score(QUERY, TEXTS))
            delta = float(np.abs(got - want).max())
            good = bool(np.isfinite(got).all()) and delta <= MAX_SCORE_DELTA[p]
            print(f"{root.name} {p}: max |Δscore| {delta:.4f}")
        else:
            want = BgeM3Embedder().encode(TEXTS)
            got = OnnxEmbedder(root / p).encode(TEXTS)
            cos = float((got * want).sum(axis=1).min())
            good = bool(np.isfinite(got).all()) and cos >= MIN_COSINE[p]
            print(f"{root.name} {p}: min cosine to torch {cos:.4f}")
        ok = ok and good
    return ok


def main() -> int:
    force = "--force" in sys.argv[1:]
    for model_id, revision, reranker in (
        (BgeM3Embedder.MODEL, BgeM3Embedder.REVISION, False),
        (BgeReranker.MODEL, BgeReranker.REVISION, True),
    ):
        root = OUT / model_id.split("/")[1]
        if root.exists() and not force:
            # cache keys name model+revision+precision only: a new export under
            # the same name would mix with vectors cached from the old one
            print(f"{root} exists; pass --force and clear data/processed/e caches")
            return 1
        staged = root.with_name(root.name + ".staging")
        shutil.rmtree(staged, ignore_errors=True)
        export(model_id, revision, reranker, staged)
        if not check(staged, reranker):
            print(f"{staged}: parity check failed; live export left untouched")
            return 1
        shutil.rmtree(root, ignore_errors=True)
        staged.rename(root)  # publish only a complete, checked export
        for d in root.iterdir():
            size = sum(f.stat().st_size for f in d.iterdir()) / 2**20
            print(f"{d}: {size:,.0f} MiB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
