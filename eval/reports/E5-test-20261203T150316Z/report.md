# Eval report E5-test-20261203T150316Z

- config: E5
- split: test
- commit: 988aa587bafcc30d4301be018aafd946e9fdbe7a
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024
- usage: {'calls': 62, 'prompt_tokens': 132618, 'completion_tokens': 5046}
- prompt_version: answer-v1
- dataset: eval/data/luatgt-temporalqa-v1.jsonl
- dataset_sha256: 1660d74b20c0a7b8cb755b60d6902a0922bf3502bbbec800fd3fd1943ce2b4d5
- corpus: data/processed/consolidated
- corpus_sha256: da159278392cc57914a50a5d4398bf325c12c8786617abb4f26eca6f8aa9712d
- samples: 62
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- k_candidates: 30
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-03T15:03:16+00:00
- rescored: {'commit': 'c6c0be1508c9b1f5820fd38cc241dfdeac2d4bc7', 'dirty': True, 'at': '2026-12-03T19:07:48+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 1.00 [1.00, 1.00] n=20 | 0.88 [0.75, 0.97] n=20 | 0.95 [0.85, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 0.95 [0.85, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 0.89 [0.76, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | - | - | - |
| B | 1.00 [1.00, 1.00] n=17 | 0.88 [0.76, 0.97] n=17 | 1.00 [1.00, 1.00] n=17 | 1.00 [1.00, 1.00] n=17 | 1.00 [1.00, 1.00] n=17 | 1.00 [1.00, 1.00] n=17 | 0.87 [0.75, 0.97] n=17 | 1.00 [1.00, 1.00] n=17 | - | - | - |
| C | 0.67 [0.33, 0.89] n=9 | 0.96 [0.89, 1.00] n=9 | 0.83 [0.67, 0.94] n=9 | 0.89 [0.67, 1.00] n=9 | 0.83 [0.67, 0.94] n=9 | 1.00 [1.00, 1.00] n=9 | 0.94 [0.83, 1.00] n=9 | 0.34 [0.23, 0.46] n=9 | - | - | - |
| D | - | 0.90 [0.70, 1.00] n=10 | 0.90 [0.70, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 0.95 [0.85, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=6 | - | - | - | 1.00 [1.00, 1.00] n=6 | - | - | - |
| colloquial | 0.80 [0.50, 1.00] n=10 | 0.92 [0.81, 1.00] n=13 | 0.92 [0.81, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.92 [0.81, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.74 [0.58, 0.90] n=13 | 0.82 [0.64, 1.00] n=13 | - | - | - |
| all | 0.93 [0.85, 1.00] n=46 | 0.90 [0.83, 0.96] n=56 | 0.94 [0.88, 0.99] n=56 | 0.98 [0.95, 1.00] n=62 | 0.96 [0.90, 0.99] n=56 | 1.00 [1.00, 1.00] n=56 | 0.91 [0.84, 0.96] n=56 | 0.90 [0.84, 0.96] n=62 | 0.86 [0.50, 1.00] n=62 | 1.00 [1.00, 1.00] n=62 | n=0 |
