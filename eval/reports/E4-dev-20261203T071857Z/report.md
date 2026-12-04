# Eval report E4-dev-20261203T071857Z

- config: E4
- split: dev
- commit: ab21209004f851cc05c50e7cdb53bbfe76335c3f
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048
- reranker: None
- usage: {'calls': 117, 'prompt_tokens': 235081, 'completion_tokens': 9455}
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
- created_at: 2026-12-03T07:18:57+00:00
- rescored: {'commit': 'c6c0be1508c9b1f5820fd38cc241dfdeac2d4bc7', 'dirty': True, 'at': '2026-12-03T19:07:45+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.97 [0.93, 1.00] n=40 | 0.80 [0.68, 0.90] n=40 | 0.90 [0.80, 0.97] n=40 | 1.00 [1.00, 1.00] n=40 | 0.95 [0.88, 1.00] n=40 | 0.97 [0.93, 1.00] n=40 | 0.84 [0.74, 0.93] n=40 | 1.00 [1.00, 1.00] n=40 | - | - | - |
| B | 0.90 [0.80, 1.00] n=30 | 0.83 [0.71, 0.93] n=29 | 0.87 [0.73, 0.97] n=30 | 0.97 [0.90, 1.00] n=30 | 0.93 [0.83, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 0.85 [0.75, 0.94] n=30 | 1.00 [1.00, 1.00] n=30 | - | - | - |
| C | 0.87 [0.67, 1.00] n=15 | 0.92 [0.81, 1.00] n=15 | 0.90 [0.80, 1.00] n=15 | 0.93 [0.80, 1.00] n=15 | 0.90 [0.80, 1.00] n=15 | 1.00 [1.00, 1.00] n=15 | 0.92 [0.80, 1.00] n=15 | 0.33 [0.28, 0.39] n=15 | - | - | - |
| D | - | 0.88 [0.74, 1.00] n=20 | 0.95 [0.85, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 0.91 [0.81, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - |
| colloquial | 0.94 [0.82, 1.00] n=17 | 0.78 [0.63, 0.91] n=23 | 0.91 [0.78, 1.00] n=23 | 1.00 [1.00, 1.00] n=23 | 0.96 [0.87, 1.00] n=23 | 0.96 [0.87, 1.00] n=23 | 0.77 [0.64, 0.90] n=23 | 0.81 [0.67, 0.93] n=23 | - | - | - |
| all | 0.93 [0.87, 0.98] n=85 | 0.84 [0.78, 0.89] n=104 | 0.90 [0.84, 0.95] n=105 | 0.98 [0.96, 1.00] n=117 | 0.95 [0.90, 0.98] n=105 | 0.99 [0.97, 1.00] n=105 | 0.87 [0.81, 0.92] n=105 | 0.91 [0.88, 0.95] n=117 | 0.86 [0.65, 1.00] n=117 | 1.00 [1.00, 1.00] n=117 | n=0 |
