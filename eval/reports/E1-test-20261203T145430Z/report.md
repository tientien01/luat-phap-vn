# Eval report E1-test-20261203T145430Z

- config: E1
- split: test
- commit: 988aa587bafcc30d4301be018aafd946e9fdbe7a
- dirty: False
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048
- reranker: None
- usage: {'calls': 62, 'prompt_tokens': 85396, 'completion_tokens': 5098}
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
- created_at: 2026-12-03T14:54:30+00:00
- rescored: {'commit': 'c6c0be1508c9b1f5820fd38cc241dfdeac2d4bc7', 'dirty': True, 'at': '2026-12-03T19:07:40+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.80 [0.60, 0.95] n=20 | 0.84 [0.68, 1.00] n=19 | 0.80 [0.60, 0.95] n=20 | 0.95 [0.85, 1.00] n=20 | 0.80 [0.60, 0.95] n=20 | 0.95 [0.85, 1.00] n=20 | 0.52 [0.38, 0.70] n=20 | 0.35 [0.27, 0.46] n=20 | - | - | - |
| B | 1.00 [1.00, 1.00] n=17 | 0.94 [0.82, 1.00] n=17 | 0.94 [0.82, 1.00] n=17 | 1.00 [1.00, 1.00] n=17 | 0.94 [0.82, 1.00] n=17 | 0.94 [0.82, 1.00] n=17 | 0.58 [0.43, 0.74] n=17 | 0.39 [0.32, 0.46] n=17 | - | - | - |
| C | 0.67 [0.33, 0.89] n=9 | 0.94 [0.83, 1.00] n=9 | 0.83 [0.67, 0.95] n=9 | 0.78 [0.44, 1.00] n=9 | 0.83 [0.67, 0.95] n=9 | 0.94 [0.83, 1.00] n=9 | 0.83 [0.67, 1.00] n=9 | 0.22 [0.14, 0.30] n=9 | - | - | - |
| D | - | 0.85 [0.60, 1.00] n=10 | 0.90 [0.70, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 0.86 [0.65, 1.00] n=10 | 0.69 [0.60, 0.77] n=10 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=6 | - | - | - | 0.38 [0.25, 0.50] n=6 | - | - | - |
| colloquial | 0.70 [0.40, 1.00] n=10 | 0.85 [0.65, 1.00] n=13 | 0.85 [0.65, 1.00] n=13 | 0.92 [0.77, 1.00] n=13 | 0.85 [0.65, 1.00] n=13 | 0.96 [0.88, 1.00] n=13 | 0.53 [0.36, 0.72] n=13 | 0.38 [0.29, 0.46] n=13 | - | - | - |
| all | 0.85 [0.74, 0.93] n=46 | 0.89 [0.81, 0.96] n=55 | 0.87 [0.78, 0.95] n=56 | 0.95 [0.89, 1.00] n=62 | 0.88 [0.80, 0.96] n=56 | 0.96 [0.90, 1.00] n=56 | 0.65 [0.55, 0.74] n=56 | 0.40 [0.35, 0.45] n=62 | 0.67 [0.33, 1.00] n=62 | 1.00 [1.00, 1.00] n=62 | n=0 |
