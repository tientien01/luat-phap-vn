# Eval report B1-test-20261202T172533Z

- config: B1
- split: test
- commit: 543cc882aed8437ce76f08feac5fe2cd66877afd
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3
- usage: {'calls': 62, 'prompt_tokens': 187515, 'completion_tokens': 6888}
- prompt_version: answer-v1
- dataset: eval/data/luatgt-temporalqa-v1.jsonl
- dataset_sha256: 1660d74b20c0a7b8cb755b60d6902a0922bf3502bbbec800fd3fd1943ce2b4d5
- corpus: data/processed/consolidated
- corpus_sha256: 3253f7e19b593dc07edf2406f8f293119ee3b7cc634cfc54b06aa8cb1d1325bf
- samples: 62
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-02T17:25:33+00:00
- rescored: {'commit': '11a926c406ca48a7376752ea1f2b4bd9b68f88c9', 'dirty': True, 'at': '2026-12-03T05:33:36+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.60 [0.35, 0.80] n=20 | 0.10 [0.00, 0.25] n=20 | 0.10 [0.00, 0.25] n=20 | 1.00 [1.00, 1.00] n=20 | 0.50 [0.25, 0.70] n=20 | 0.75 [0.55, 0.95] n=20 | 0.25 [0.14, 0.39] n=20 | 0.44 [0.37, 0.52] n=20 | - | - | - |
| B | 0.29 [0.12, 0.53] n=17 | 0.12 [0.00, 0.31] n=16 | 0.12 [0.00, 0.29] n=17 | 0.94 [0.82, 1.00] n=17 | 0.47 [0.24, 0.71] n=17 | 0.53 [0.29, 0.76] n=17 | 0.36 [0.17, 0.56] n=17 | 0.25 [0.18, 0.32] n=17 | - | - | - |
| C | 0.00 [0.00, 0.00] n=9 | 0.41 [0.11, 0.70] n=9 | 0.33 [0.11, 0.61] n=9 | 1.00 [1.00, 1.00] n=9 | 0.39 [0.11, 0.67] n=9 | 0.50 [0.17, 0.78] n=9 | 0.40 [0.13, 0.68] n=9 | 0.49 [0.38, 0.60] n=9 | - | - | - |
| D | - | 0.46 [0.16, 0.75] n=10 | 0.60 [0.30, 0.90] n=10 | 1.00 [1.00, 1.00] n=10 | 0.80 [0.50, 1.00] n=10 | 0.80 [0.50, 1.00] n=10 | 0.72 [0.47, 0.93] n=10 | 0.70 [0.63, 0.78] n=10 | - | - | - |
| E | - | - | - | 0.83 [0.50, 1.00] n=6 | - | - | - | 0.62 [0.45, 0.78] n=6 | - | - | - |
| colloquial | 0.30 [0.00, 0.60] n=10 | 0.38 [0.15, 0.69] n=13 | 0.35 [0.12, 0.62] n=13 | 1.00 [1.00, 1.00] n=13 | 0.31 [0.08, 0.62] n=13 | 0.35 [0.12, 0.62] n=13 | 0.22 [0.05, 0.43] n=13 | 0.34 [0.22, 0.46] n=13 | - | - | - |
| all | 0.37 [0.24, 0.52] n=46 | 0.22 [0.12, 0.33] n=55 | 0.23 [0.13, 0.34] n=56 | 0.97 [0.92, 1.00] n=62 | 0.53 [0.41, 0.65] n=56 | 0.65 [0.53, 0.77] n=56 | 0.40 [0.29, 0.50] n=56 | 0.45 [0.40, 0.51] n=62 | 0.83 [0.50, 1.00] n=62 | 0.83 [0.43, 1.00] n=62 | n=0 |
