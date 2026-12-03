# Eval report E5-dev-20261203T072308Z

- config: E5
- split: dev
- commit: ab21209004f851cc05c50e7cdb53bbfe76335c3f
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024
- usage: {'calls': 117, 'prompt_tokens': 242522, 'completion_tokens': 8887}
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
- created_at: 2026-12-03T07:23:08+00:00
- rescored: {'commit': 'c6c0be1508c9b1f5820fd38cc241dfdeac2d4bc7', 'dirty': True, 'at': '2026-12-03T19:07:47+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 1.00 [1.00, 1.00] n=40 | 0.90 [0.82, 0.96] n=40 | 0.97 [0.93, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | 0.95 [0.88, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | - | - | - |
| B | 0.93 [0.83, 1.00] n=30 | 0.98 [0.95, 1.00] n=28 | 0.93 [0.83, 1.00] n=30 | 0.93 [0.83, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 0.94 [0.87, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | - | - | - |
| C | 0.93 [0.80, 1.00] n=15 | 1.00 [1.00, 1.00] n=15 | 0.97 [0.90, 1.00] n=15 | 0.93 [0.80, 1.00] n=15 | 0.97 [0.90, 1.00] n=15 | 1.00 [1.00, 1.00] n=15 | 0.97 [0.90, 1.00] n=15 | 0.32 [0.25, 0.40] n=15 | - | - | - |
| D | - | 0.96 [0.88, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=17 | 0.90 [0.78, 1.00] n=23 | 0.96 [0.87, 1.00] n=23 | 1.00 [1.00, 1.00] n=23 | 1.00 [1.00, 1.00] n=23 | 1.00 [1.00, 1.00] n=23 | 0.89 [0.79, 0.98] n=23 | 0.80 [0.67, 0.93] n=23 | - | - | - |
| all | 0.96 [0.93, 1.00] n=85 | 0.95 [0.91, 0.98] n=103 | 0.97 [0.93, 1.00] n=105 | 0.97 [0.95, 1.00] n=117 | 1.00 [0.98, 1.00] n=105 | 1.00 [1.00, 1.00] n=105 | 0.96 [0.93, 0.98] n=105 | 0.91 [0.87, 0.95] n=117 | 0.80 [0.56, 1.00] n=117 | 1.00 [1.00, 1.00] n=117 | n=0 |
