# Eval report E1-dev-20261203T172156Z

- config: E1
- split: dev
- commit: 6295a329981f3c62a54ac74a2c68b6cb6f9d3945
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048
- reranker: None
- usage: {'calls': 117, 'prompt_tokens': 159755, 'completion_tokens': 9205}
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
- created_at: 2026-12-03T17:21:56+00:00
- rescored: {'commit': 'c6c0be1508c9b1f5820fd38cc241dfdeac2d4bc7', 'dirty': True, 'at': '2026-12-03T19:07:40+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.90 [0.80, 0.97] n=40 | 0.88 [0.78, 0.97] n=39 | 0.88 [0.78, 0.97] n=40 | 0.97 [0.93, 1.00] n=40 | 0.85 [0.72, 0.95] n=40 | 0.95 [0.88, 1.00] n=40 | 0.60 [0.49, 0.72] n=40 | 0.38 [0.33, 0.45] n=40 | - | - | - |
| B | 0.97 [0.90, 1.00] n=30 | 0.97 [0.90, 1.00] n=30 | 0.97 [0.90, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 0.97 [0.90, 1.00] n=30 | 0.97 [0.90, 1.00] n=30 | 0.62 [0.51, 0.74] n=30 | 0.37 [0.31, 0.42] n=30 | - | - | - |
| C | 0.60 [0.33, 0.80] n=15 | 0.93 [0.83, 1.00] n=15 | 0.77 [0.63, 0.90] n=15 | 0.67 [0.47, 0.87] n=15 | 0.77 [0.63, 0.90] n=15 | 0.93 [0.83, 1.00] n=15 | 0.84 [0.70, 0.97] n=15 | 0.19 [0.16, 0.23] n=15 | - | - | - |
| D | - | 0.81 [0.63, 0.95] n=20 | 0.85 [0.70, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 0.90 [0.75, 1.00] n=20 | 0.95 [0.85, 1.00] n=20 | 0.72 [0.56, 0.88] n=20 | 0.53 [0.43, 0.62] n=20 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - | 0.35 [0.24, 0.45] n=12 | - | - | - |
| colloquial | 0.76 [0.53, 0.94] n=17 | 0.92 [0.80, 1.00] n=22 | 0.87 [0.74, 0.98] n=23 | 0.91 [0.78, 1.00] n=23 | 0.83 [0.70, 0.96] n=23 | 0.96 [0.87, 1.00] n=23 | 0.69 [0.54, 0.83] n=23 | 0.37 [0.29, 0.45] n=23 | - | - | - |
| all | 0.87 [0.79, 0.94] n=85 | 0.90 [0.85, 0.95] n=104 | 0.88 [0.82, 0.93] n=105 | 0.95 [0.91, 0.99] n=117 | 0.88 [0.82, 0.93] n=105 | 0.95 [0.90, 0.99] n=105 | 0.66 [0.59, 0.73] n=105 | 0.38 [0.34, 0.41] n=117 | 0.67 [0.44, 0.90] n=117 | 1.00 [1.00, 1.00] n=117 | n=0 |
