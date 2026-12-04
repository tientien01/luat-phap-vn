# Eval report E2-dev-20261203T172633Z

- config: E2
- split: dev
- commit: 6295a329981f3c62a54ac74a2c68b6cb6f9d3945
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048
- reranker: None
- usage: {'calls': 117, 'prompt_tokens': 165772, 'completion_tokens': 9130}
- prompt_version: answer-v1
- dataset: eval/data/luatgt-temporalqa-v1.jsonl
- dataset_sha256: 1660d74b20c0a7b8cb755b60d6902a0922bf3502bbbec800fd3fd1943ce2b4d5
- corpus: data/processed/consolidated
- corpus_sha256: da159278392cc57914a50a5d4398bf325c12c8786617abb4f26eca6f8aa9712d
- samples: 117
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- k_candidates: 30
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-03T17:26:33+00:00
- rescored: {'commit': 'c6c0be1508c9b1f5820fd38cc241dfdeac2d4bc7', 'dirty': True, 'at': '2026-12-03T19:07:42+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.93 [0.85, 1.00] n=40 | 0.86 [0.75, 0.96] n=40 | 0.88 [0.78, 0.97] n=40 | 1.00 [1.00, 1.00] n=40 | 0.88 [0.78, 0.97] n=40 | 0.93 [0.85, 1.00] n=40 | 0.60 [0.48, 0.72] n=40 | 0.36 [0.31, 0.43] n=40 | - | - | - |
| B | 0.93 [0.83, 1.00] n=30 | 0.90 [0.77, 1.00] n=30 | 0.90 [0.77, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 0.90 [0.77, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 0.58 [0.47, 0.70] n=30 | 0.38 [0.34, 0.42] n=30 | - | - | - |
| C | 0.80 [0.60, 1.00] n=15 | 0.90 [0.73, 1.00] n=15 | 0.87 [0.70, 1.00] n=15 | 0.87 [0.67, 1.00] n=15 | 0.87 [0.70, 1.00] n=15 | 0.90 [0.80, 1.00] n=15 | 0.84 [0.70, 0.97] n=15 | 0.22 [0.18, 0.26] n=15 | - | - | - |
| D | - | 0.96 [0.89, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 0.77 [0.63, 0.89] n=20 | 0.51 [0.42, 0.59] n=20 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - | 0.43 [0.32, 0.56] n=12 | - | - | - |
| colloquial | 0.76 [0.53, 0.94] n=17 | 0.79 [0.63, 0.92] n=23 | 0.83 [0.69, 0.96] n=23 | 1.00 [1.00, 1.00] n=23 | 0.83 [0.69, 0.96] n=23 | 0.87 [0.74, 1.00] n=23 | 0.57 [0.42, 0.71] n=23 | 0.34 [0.27, 0.42] n=23 | - | - | - |
| all | 0.91 [0.84, 0.96] n=85 | 0.90 [0.84, 0.95] n=105 | 0.90 [0.85, 0.95] n=105 | 0.98 [0.96, 1.00] n=117 | 0.90 [0.85, 0.95] n=105 | 0.96 [0.91, 0.99] n=105 | 0.66 [0.60, 0.73] n=105 | 0.38 [0.35, 0.42] n=117 | 0.86 [0.67, 1.00] n=117 | 1.00 [1.00, 1.00] n=117 | n=0 |
