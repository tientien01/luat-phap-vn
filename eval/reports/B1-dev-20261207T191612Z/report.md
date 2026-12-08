# Eval report B1-dev-20261207T191612Z

- config: B1
- split: dev
- commit: 1983e9970149122cf7c8b3bc495612251be2d26c
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181
- reranker: None
- usage: {'calls': 211, 'prompt_tokens': 639708, 'completion_tokens': 19916}
- prompt_version: answer-v1
- dataset: eval/data/luatgt-temporalqa-v2.jsonl
- dataset_sha256: bf3b373b03b86bf9960e5fc47079531f496fc2441084f59d05945e3a8fcef19b
- corpus: data/processed/consolidated
- corpus_sha256: da159278392cc57914a50a5d4398bf325c12c8786617abb4f26eca6f8aa9712d
- samples: 211
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- k_candidates: None
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-07T19:16:12+00:00
- rescored: {'commit': '16b652cf479642c212a14f82f5d631aced497cc9', 'dirty': True, 'at': '2026-12-08T01:15:23+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.37 [0.25, 0.48] n=71 | 0.21 [0.13, 0.31] n=70 | 0.21 [0.11, 0.31] n=71 | 0.99 [0.96, 1.00] n=71 | 0.39 [0.28, 0.51] n=71 | 0.48 [0.35, 0.61] n=71 | 0.26 [0.17, 0.34] n=71 | 0.29 [0.26, 0.33] n=71 | - | - | - |
| B | 0.53 [0.40, 0.65] n=57 | 0.25 [0.16, 0.36] n=56 | 0.30 [0.19, 0.42] n=57 | 0.98 [0.95, 1.00] n=57 | 0.37 [0.25, 0.49] n=57 | 0.51 [0.39, 0.63] n=57 | 0.19 [0.12, 0.26] n=57 | 0.26 [0.22, 0.30] n=57 | - | - | - |
| C | 0.04 [0.00, 0.11] n=27 | 0.24 [0.12, 0.37] n=25 | 0.22 [0.11, 0.33] n=27 | 0.93 [0.81, 1.00] n=27 | 0.30 [0.19, 0.43] n=27 | 0.41 [0.30, 0.52] n=27 | 0.25 [0.15, 0.36] n=27 | 0.42 [0.34, 0.49] n=27 | - | - | - |
| D | - | 0.59 [0.43, 0.74] n=34 | 0.66 [0.51, 0.80] n=35 | 0.97 [0.91, 1.00] n=35 | 0.74 [0.60, 0.89] n=35 | 0.83 [0.71, 0.94] n=35 | 0.60 [0.47, 0.74] n=35 | 0.40 [0.34, 0.45] n=35 | - | - | - |
| E | - | - | - | 0.76 [0.57, 0.90] n=21 | - | - | - | 0.43 [0.36, 0.50] n=21 | - | - | - |
| colloquial | 0.33 [0.17, 0.50] n=30 | 0.17 [0.06, 0.29] n=33 | 0.19 [0.08, 0.32] n=36 | 0.88 [0.79, 0.95] n=43 | 0.29 [0.15, 0.44] n=36 | 0.43 [0.28, 0.57] n=36 | 0.20 [0.12, 0.30] n=36 | 0.35 [0.30, 0.39] n=43 | - | - | - |
| all | 0.37 [0.30, 0.45] n=155 | 0.30 [0.24, 0.36] n=185 | 0.32 [0.26, 0.39] n=190 | 0.95 [0.92, 0.98] n=211 | 0.44 [0.37, 0.50] n=190 | 0.54 [0.47, 0.61] n=190 | 0.30 [0.25, 0.35] n=190 | 0.33 [0.31, 0.35] n=211 | 0.76 [0.56, 0.92] n=211 | 0.76 [0.56, 0.94] n=211 | n=0 |
