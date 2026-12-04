# Eval report E4-test-20261203T150058Z

- config: E4
- split: test
- commit: 988aa587bafcc30d4301be018aafd946e9fdbe7a
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048
- reranker: None
- usage: {'calls': 62, 'prompt_tokens': 120517, 'completion_tokens': 5128}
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
- created_at: 2026-12-03T15:00:58+00:00
- rescored: {'commit': 'c6c0be1508c9b1f5820fd38cc241dfdeac2d4bc7', 'dirty': True, 'at': '2026-12-03T19:07:46+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.95 [0.85, 1.00] n=20 | 0.78 [0.60, 0.93] n=20 | 0.85 [0.65, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | 0.90 [0.75, 1.00] n=20 | 0.95 [0.85, 1.00] n=20 | 0.88 [0.73, 1.00] n=20 | 1.00 [1.00, 1.00] n=20 | - | - | - |
| B | 0.88 [0.71, 1.00] n=17 | 0.91 [0.75, 1.00] n=16 | 0.88 [0.71, 1.00] n=17 | 0.94 [0.82, 1.00] n=17 | 0.94 [0.82, 1.00] n=17 | 0.94 [0.82, 1.00] n=17 | 0.79 [0.64, 0.96] n=17 | 1.00 [1.00, 1.00] n=17 | - | - | - |
| C | 0.78 [0.44, 1.00] n=9 | 0.89 [0.67, 1.00] n=9 | 0.83 [0.56, 1.00] n=9 | 1.00 [1.00, 1.00] n=9 | 0.83 [0.56, 1.00] n=9 | 0.89 [0.72, 1.00] n=9 | 0.85 [0.65, 1.00] n=9 | 0.40 [0.29, 0.49] n=9 | - | - | - |
| D | - | 0.74 [0.53, 0.94] n=10 | 0.90 [0.70, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 0.88 [0.72, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=6 | - | - | - | 1.00 [1.00, 1.00] n=6 | - | - | - |
| colloquial | 0.60 [0.30, 0.90] n=10 | 0.68 [0.45, 0.88] n=13 | 0.73 [0.46, 0.92] n=13 | 1.00 [1.00, 1.00] n=13 | 0.73 [0.46, 0.92] n=13 | 0.85 [0.65, 1.00] n=13 | 0.60 [0.38, 0.82] n=13 | 0.83 [0.65, 1.00] n=13 | - | - | - |
| all | 0.89 [0.80, 0.98] n=46 | 0.83 [0.73, 0.91] n=55 | 0.87 [0.78, 0.95] n=56 | 0.98 [0.95, 1.00] n=62 | 0.92 [0.84, 0.98] n=56 | 0.95 [0.88, 0.99] n=56 | 0.85 [0.77, 0.93] n=56 | 0.91 [0.86, 0.96] n=62 | 0.86 [0.50, 1.00] n=62 | 1.00 [1.00, 1.00] n=62 | n=0 |
