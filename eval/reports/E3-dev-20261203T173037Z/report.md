# Eval report E3-dev-20261203T173037Z

- config: E3
- split: dev
- commit: 6295a329981f3c62a54ac74a2c68b6cb6f9d3945
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048
- reranker: None
- usage: {'calls': 117, 'prompt_tokens': 168988, 'completion_tokens': 8736}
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
- created_at: 2026-12-03T17:30:37+00:00
- rescored: {'commit': 'c6c0be1508c9b1f5820fd38cc241dfdeac2d4bc7', 'dirty': True, 'at': '2026-12-03T19:07:44+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.97 [0.93, 1.00] n=40 | 0.91 [0.82, 0.99] n=40 | 0.93 [0.82, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | 0.93 [0.82, 1.00] n=40 | 0.97 [0.93, 1.00] n=40 | 0.84 [0.74, 0.93] n=40 | 1.00 [1.00, 1.00] n=40 | - | - | - |
| B | 0.97 [0.90, 1.00] n=30 | 0.97 [0.90, 1.00] n=29 | 0.93 [0.83, 1.00] n=30 | 0.97 [0.90, 1.00] n=30 | 0.97 [0.90, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 0.85 [0.75, 0.94] n=30 | 1.00 [1.00, 1.00] n=30 | - | - | - |
| C | 0.87 [0.67, 1.00] n=15 | 0.90 [0.80, 1.00] n=15 | 0.90 [0.80, 1.00] n=15 | 1.00 [1.00, 1.00] n=15 | 0.90 [0.80, 1.00] n=15 | 1.00 [1.00, 1.00] n=15 | 0.88 [0.75, 1.00] n=15 | 0.33 [0.27, 0.38] n=15 | - | - | - |
| D | - | 0.96 [0.89, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 0.93 [0.85, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - |
| colloquial | 0.94 [0.82, 1.00] n=17 | 0.88 [0.74, 1.00] n=23 | 0.91 [0.78, 1.00] n=23 | 1.00 [1.00, 1.00] n=23 | 0.91 [0.78, 1.00] n=23 | 0.96 [0.87, 1.00] n=23 | 0.76 [0.63, 0.88] n=23 | 0.80 [0.67, 0.93] n=23 | - | - | - |
| all | 0.95 [0.91, 0.99] n=85 | 0.94 [0.89, 0.97] n=104 | 0.94 [0.89, 0.98] n=105 | 0.99 [0.97, 1.00] n=117 | 0.95 [0.90, 0.98] n=105 | 0.99 [0.97, 1.00] n=105 | 0.87 [0.81, 0.91] n=105 | 0.91 [0.87, 0.95] n=117 | 0.92 [0.75, 1.00] n=117 | 1.00 [1.00, 1.00] n=117 | n=0 |
