"""Model latency and peak memory per backend (plan M6a step 2): torch vs ONNX
fp32 vs ONNX int8, one fresh process each. Per dev question: encode the
question, rerank 20 corpus chunks (the API's query-time model work).

Usage: uv run --group embed python eval/bench_models.py [--n 30]
Run alone: other CPU work skews the numbers.
"""

import argparse
import ctypes
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

BACKENDS = ("torch", "fp32", "int8")
RERANK_N = 20


def peak_rss_mib() -> float:
    if sys.platform == "win32":

        class Counters(ctypes.Structure):
            _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [
                (n, ctypes.c_size_t)
                for n in ("peak_ws", "ws", "a", "b", "c", "d", "pagefile", "peak_pf")
            ]

        c = Counters()
        c.cb = ctypes.sizeof(c)
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]
        k32.GetCurrentProcess.restype = ctypes.c_void_p  # 64-bit pseudo handle
        get = k32.K32GetProcessMemoryInfo
        get.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong]
        if not get(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):
            raise ctypes.WinError(ctypes.get_last_error())  # type: ignore[attr-defined]
        return c.peak_ws / 2**20
    import resource

    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss / 2**20 if sys.platform == "darwin" else rss / 1024  # B vs KiB


def one(backend: str, n: int) -> dict[str, object]:
    from eval.baselines.e import MAX_SEQ_LENGTH
    from eval.schema import load_samples
    from luatgt.ingest.index import load_chunks
    from luatgt.retrieval.embed import BgeM3Embedder, OnnxEmbedder
    from luatgt.retrieval.rerank import BgeReranker, OnnxReranker

    t0 = time.perf_counter()
    if backend == "torch":
        emb: BgeM3Embedder | OnnxEmbedder = BgeM3Embedder(MAX_SEQ_LENGTH)
        rer: BgeReranker | OnnxReranker = BgeReranker()
    else:
        emb = OnnxEmbedder(Path("models/onnx/bge-m3") / backend, MAX_SEQ_LENGTH)
        rer = OnnxReranker(Path("models/onnx/bge-reranker-v2-m3") / backend)
    load_s = time.perf_counter() - t0
    chunks = load_chunks(emb.count_tokens, Path("data/processed/consolidated"))
    rng = np.random.default_rng(0)
    samples = [
        s
        for s in load_samples(Path("eval/data/luatgt-temporalqa-v1.jsonl"))
        if s.split == "dev"
    ][:n]
    ms: list[float] = []
    for s in samples:
        texts = [chunks[i].text for i in rng.choice(len(chunks), RERANK_N, False)]
        t = time.perf_counter()
        emb.encode([s.question])
        rer.score(s.question, texts)
        ms.append((time.perf_counter() - t) * 1000)
    return {
        "backend": backend,
        "questions": len(ms),
        "load_s": round(load_s, 1),
        "p50_ms": round(float(np.percentile(ms, 50))),
        "p95_ms": round(float(np.percentile(ms, 95))),
        "peak_rss_mib": round(peak_rss_mib()),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=30)
    parser.add_argument("--one", choices=BACKENDS)
    args = parser.parse_args()
    if args.one:
        print(json.dumps(one(args.one, args.n)))
        return 0
    for b in BACKENDS:  # fresh process: peak memory of that backend only
        cmd = [sys.executable, __file__, "--one", b, "--n", str(args.n)]
        out = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(out.stdout.strip().splitlines()[-1], flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
