# Eval report B1-test-20261208T012350Z

- config: B1
- split: test
- commit: 9496940d589ec5acf42d2dfac150942fa29deac1
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181
- reranker: None
- usage: {'calls': 105, 'prompt_tokens': 318389, 'completion_tokens': 10739}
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
- created_at: 2026-12-08T01:23:50+00:00

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.51 [0.34, 0.69] n=35 | 0.11 [0.03, 0.23] n=35 | 0.11 [0.03, 0.23] n=35 | 1.00 [1.00, 1.00] n=35 | 0.46 [0.29, 0.63] n=35 | 0.66 [0.49, 0.80] n=35 | 0.23 [0.14, 0.33] n=35 | 0.30 [0.25, 0.34] n=35 | - | - | - |
| B | 0.29 [0.14, 0.46] n=28 | 0.18 [0.04, 0.32] n=28 | 0.18 [0.04, 0.32] n=28 | 1.00 [1.00, 1.00] n=28 | 0.46 [0.29, 0.64] n=28 | 0.54 [0.36, 0.71] n=28 | 0.32 [0.19, 0.47] n=28 | 0.24 [0.19, 0.30] n=28 | - | - | - |
| C | 0.00 [0.00, 0.00] n=13 | 0.24 [0.07, 0.46] n=13 | 0.27 [0.08, 0.46] n=13 | 1.00 [1.00, 1.00] n=13 | 0.38 [0.15, 0.62] n=13 | 0.54 [0.31, 0.73] n=13 | 0.40 [0.18, 0.62] n=13 | 0.34 [0.23, 0.44] n=13 | - | - | - |
| D | - | 0.53 [0.31, 0.75] n=18 | 0.61 [0.39, 0.83] n=18 | 1.00 [1.00, 1.00] n=18 | 0.78 [0.61, 0.94] n=18 | 0.78 [0.61, 0.94] n=18 | 0.67 [0.48, 0.87] n=18 | 0.44 [0.38, 0.49] n=18 | - | - | - |
| E | - | - | - | 0.91 [0.73, 1.00] n=11 | - | - | - | 0.40 [0.32, 0.49] n=11 | - | - | - |
| colloquial | 0.25 [0.10, 0.45] n=20 | 0.24 [0.09, 0.41] n=23 | 0.26 [0.09, 0.43] n=23 | 1.00 [1.00, 1.00] n=23 | 0.30 [0.13, 0.52] n=23 | 0.41 [0.22, 0.61] n=23 | 0.19 [0.08, 0.32] n=23 | 0.25 [0.19, 0.32] n=23 | - | - | - |
| all | 0.34 [0.24, 0.45] n=76 | 0.23 [0.16, 0.32] n=94 | 0.25 [0.17, 0.34] n=94 | 0.99 [0.97, 1.00] n=105 | 0.51 [0.40, 0.61] n=94 | 0.63 [0.53, 0.72] n=94 | 0.36 [0.28, 0.44] n=94 | 0.32 [0.29, 0.35] n=105 | 1.00 [1.00, 1.00] n=105 | 0.91 [0.71, 1.00] n=105 | n=0 |
