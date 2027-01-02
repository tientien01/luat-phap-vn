---
license: apache-2.0
language:
- vi
library_name: sentence-transformers
pipeline_tag: text-ranking
base_model: syntriq/lupe-multilingual-reranker-small
tags:
- cross-encoder
- reranker
- legal
- distillation
---

# Vietnamese traffic-law reranker (distilled, 141M)

A small cross-encoder that ranks provisions of Vietnamese road-traffic law for a
question. It starts from
[lupe-multilingual-reranker-small](https://huggingface.co/syntriq/lupe-multilingual-reranker-small)
and learns the score gaps of
[bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) (MarginMSE).
Both are Apache-2.0.

## Use

```python
from sentence_transformers import CrossEncoder

model = CrossEncoder("tientien123/vn-traffic-law-reranker-small", max_length=1024)
scores = model.predict([("vượt đèn đỏ xe máy phạt bao nhiêu", "<provision text>")])
```

Scores are not on bge's scale: a refusal threshold tuned for bge does not carry over.
`onnx/model_int8.onnx` is the int8 export used for the results below.

## Results

Development split of [LuatGT-TemporalQA](https://huggingface.co/datasets/tientien123/LuatGT-TemporalQA),
ONNX int8, 155 questions, 10 candidates each. Time: 8 questions on a laptop, 2 threads.

| Model | Right passage first | In the top 5 | Time |
|---|---|---|---|
| bge-reranker-v2-m3 | 0.923 | 0.987 | 1.00 |
| lupe (start) | 0.871 | 0.987 | 0.31 |
| **this model** | 0.916 | 0.987 | 0.30 |

This is the best of 3 seeds, picked on the same split; the mean of the seeds is 0.905.

In a complete question-answering system on the test split (one run each), it gave the
same fine accuracy as bge (74 of 76) and 33 against 32 of 40 correct totals.
**That does not prove it equal to bge:** the 40 totals miss the margin set before the
run (lower bound −0.10, needed above −0.05). Lupe without our training also had 74 and
33, so no gain in the answers was seen.

## Training

- 4,351 questions written by `gpt-4.1-mini` from 1,081 provisions, each with about 8
  other passages. bge scored every pair; 3,898 questions trained the model, 421 chose
  the epoch. Provisions behind test answers were left out by whole clause.
- 3 epochs, batch 4, learning rate 2e-5, seed 2, one T4.

## Limits

- Vietnamese traffic law only; other topics were not measured.
- Generated questions: 9 of 50 reviewed samples had a fault, mostly a passage marked
  wrong that also answers. The model learns bge's gaps, its mistakes included.
- Not legal advice.
