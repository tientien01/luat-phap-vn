# Eval report B0-dev-20261202T162647Z

- config: B0
- split: dev
- commit: bf980ab6ae6227342662c66cda55271f6ac6503d
- dirty: True
- chat_model: answer-main
- embedder: None
- prompt_version: answer-v1
- dataset: eval/data/luatgt-temporalqa-v1.jsonl
- dataset_sha256: 1660d74b20c0a7b8cb755b60d6902a0922bf3502bbbec800fd3fd1943ce2b4d5
- corpus: data/processed/consolidated
- corpus_sha256: 3253f7e19b593dc07edf2406f8f293119ee3b7cc634cfc54b06aa8cb1d1325bf
- samples: 117
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-02T16:26:47+00:00
- rescored: {'commit': '11a926c406ca48a7376752ea1f2b4bd9b68f88c9', 'dirty': False, 'at': '2026-12-03T05:33:34+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|
| A | 0.25 [0.12, 0.38] n=40 | 0.00 [0.00, 0.00] n=40 | 0.00 [0.00, 0.00] n=40 | 1.00 [1.00, 1.00] n=40 | - | - | - |
| B | 0.47 [0.30, 0.67] n=30 | 0.12 [0.00, 0.27] n=26 | 0.10 [0.00, 0.20] n=30 | 0.87 [0.73, 0.97] n=30 | - | - | - |
| C | 0.00 [0.00, 0.00] n=15 | 0.08 [0.00, 0.20] n=15 | 0.07 [0.00, 0.17] n=15 | 1.00 [1.00, 1.00] n=15 | - | - | - |
| D | - | 0.00 [0.00, 0.00] n=19 | 0.00 [0.00, 0.00] n=20 | 0.95 [0.85, 1.00] n=20 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - |
| colloquial | 0.12 [0.00, 0.29] n=17 | 0.06 [0.00, 0.15] n=20 | 0.04 [0.00, 0.11] n=23 | 0.87 [0.74, 1.00] n=23 | - | - | - |
| all | 0.28 [0.19, 0.38] n=85 | 0.04 [0.01, 0.08] n=100 | 0.04 [0.01, 0.08] n=105 | 0.96 [0.91, 0.99] n=117 | 0.71 [0.47, 0.92] n=117 | 1.00 [1.00, 1.00] n=117 | n=0 |
