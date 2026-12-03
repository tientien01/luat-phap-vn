# Eval report B0-test-20261202T172233Z

- config: B0
- split: test
- commit: 543cc882aed8437ce76f08feac5fe2cd66877afd
- dirty: True
- chat_model: answer-main
- embedder: None
- usage: {'calls': 62, 'prompt_tokens': 16072, 'completion_tokens': 5561}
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
- created_at: 2026-12-02T17:22:33+00:00
- rescored: {'commit': '11a926c406ca48a7376752ea1f2b4bd9b68f88c9', 'dirty': True, 'at': '2026-12-03T05:33:34+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|
| A | 0.25 [0.10, 0.45] n=20 | 0.00 [0.00, 0.00] n=20 | 0.00 [0.00, 0.00] n=20 | 1.00 [1.00, 1.00] n=20 | - | - | - |
| B | 0.24 [0.06, 0.47] n=17 | 0.06 [0.00, 0.19] n=16 | 0.06 [0.00, 0.18] n=17 | 0.94 [0.82, 1.00] n=17 | - | - | - |
| C | 0.00 [0.00, 0.00] n=9 | 0.00 [0.00, 0.00] n=9 | 0.00 [0.00, 0.00] n=9 | 1.00 [1.00, 1.00] n=9 | - | - | - |
| D | - | 0.00 [0.00, 0.00] n=10 | 0.00 [0.00, 0.00] n=10 | 1.00 [1.00, 1.00] n=10 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=6 | - | - | - |
| colloquial | 0.10 [0.00, 0.30] n=10 | 0.08 [0.00, 0.25] n=12 | 0.08 [0.00, 0.23] n=13 | 0.92 [0.77, 1.00] n=13 | - | - | - |
| all | 0.20 [0.09, 0.30] n=46 | 0.02 [0.00, 0.05] n=55 | 0.02 [0.00, 0.05] n=56 | 0.98 [0.95, 1.00] n=62 | 0.86 [0.50, 1.00] n=62 | 1.00 [1.00, 1.00] n=62 | n=0 |
