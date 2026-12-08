# Eval report E12-dev-20261208T073003Z

- config: E12
- split: dev
- commit: 3485db12429fd87a530016aa3edd16a8a53424f5
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048#onnx-int8
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024#onnx-int8
- usage: {'calls': 20, 'prompt_tokens': 45227, 'completion_tokens': 1134}
- prompt_version: answer-v2
- dataset: eval/data/luatgt-temporalqa-v2.jsonl
- dataset_sha256: bf3b373b03b86bf9960e5fc47079531f496fc2441084f59d05945e3a8fcef19b
- corpus: data/processed/consolidated
- corpus_sha256: da159278392cc57914a50a5d4398bf325c12c8786617abb4f26eca6f8aa9712d
- samples: 20
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- k_candidates: 30
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-08T07:30:03+00:00
- lookup: context
- refuse_below: 0.5
- retrieve_with: both
- rerank_with: rewritten
- rerank_pool: 10
- records_version: records-v1
- qu_prompt_version: qu-v1
- violations: data/processed/violations.jsonl
- violations_sha256: 616a3d27e9e487842b439a231527f75be14e454d1ac1c7359e234989ec21fc75

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - |
| B | 1.00 [1.00, 1.00] n=8 | 0.88 [0.75, 1.00] n=8 | 1.00 [1.00, 1.00] n=8 | 1.00 [1.00, 1.00] n=8 | 1.00 [1.00, 1.00] n=8 | 1.00 [1.00, 1.00] n=8 | 0.85 [0.65, 1.00] n=8 | 1.00 [1.00, 1.00] n=8 | - | - | - |
| C | - | - | - | - | - | - | - | - | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | 0.75 [0.50, 1.00] n=12 | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=4 | 0.88 [0.62, 1.00] n=4 | 1.00 [1.00, 1.00] n=4 | 0.73 [0.45, 1.00] n=11 | 1.00 [1.00, 1.00] n=4 | 1.00 [1.00, 1.00] n=4 | 0.71 [0.42, 1.00] n=4 | 1.00 [1.00, 1.00] n=11 | - | - | - |
| all | 1.00 [1.00, 1.00] n=8 | 0.88 [0.75, 1.00] n=8 | 1.00 [1.00, 1.00] n=8 | 0.85 [0.70, 1.00] n=20 | 1.00 [1.00, 1.00] n=8 | 1.00 [1.00, 1.00] n=8 | 0.85 [0.65, 1.00] n=8 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 0.75 [0.46, 1.00] n=20 | n=0 |
