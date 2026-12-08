# Eval report B0-test-20261208T012017Z

- config: B0
- split: test
- commit: 9496940d589ec5acf42d2dfac150942fa29deac1
- dirty: True
- chat_model: answer-main
- embedder: None
- reranker: None
- usage: {'calls': 105, 'prompt_tokens': 27209, 'completion_tokens': 9468}
- prompt_version: answer-v1
- dataset: eval/data/luatgt-temporalqa-v2.jsonl
- dataset_sha256: bf3b373b03b86bf9960e5fc47079531f496fc2441084f59d05945e3a8fcef19b
- corpus: data/processed/consolidated
- corpus_sha256: da159278392cc57914a50a5d4398bf325c12c8786617abb4f26eca6f8aa9712d
- samples: 105
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- k_candidates: None
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-08T01:20:17+00:00

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|
| A | 0.26 [0.11, 0.40] n=35 | 0.00 [0.00, 0.00] n=35 | 0.00 [0.00, 0.00] n=35 | 1.00 [1.00, 1.00] n=35 | - | - | - |
| B | 0.39 [0.21, 0.57] n=28 | 0.17 [0.06, 0.30] n=27 | 0.18 [0.04, 0.36] n=28 | 0.96 [0.89, 1.00] n=28 | - | - | - |
| C | 0.00 [0.00, 0.00] n=13 | 0.00 [0.00, 0.00] n=13 | 0.00 [0.00, 0.00] n=13 | 1.00 [1.00, 1.00] n=13 | - | - | - |
| D | - | 0.06 [0.00, 0.17] n=18 | 0.06 [0.00, 0.17] n=18 | 1.00 [1.00, 1.00] n=18 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=11 | - | - | - |
| colloquial | 0.35 [0.15, 0.55] n=20 | 0.09 [0.00, 0.23] n=22 | 0.09 [0.00, 0.22] n=23 | 0.96 [0.87, 1.00] n=23 | - | - | - |
| all | 0.26 [0.17, 0.37] n=76 | 0.06 [0.02, 0.10] n=93 | 0.06 [0.02, 0.12] n=94 | 0.99 [0.97, 1.00] n=105 | 0.92 [0.73, 1.00] n=105 | 1.00 [1.00, 1.00] n=105 | n=0 |
