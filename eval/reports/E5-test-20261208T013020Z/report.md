# Eval report E5-test-20261208T013020Z

- config: E5
- split: test
- commit: 9496940d589ec5acf42d2dfac150942fa29deac1
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024
- usage: {'calls': 105, 'prompt_tokens': 201887, 'completion_tokens': 8504}
- prompt_version: answer-v1
- dataset: eval/data/luatgt-temporalqa-v2.jsonl
- dataset_sha256: bf3b373b03b86bf9960e5fc47079531f496fc2441084f59d05945e3a8fcef19b
- corpus: data/processed/consolidated
- corpus_sha256: da159278392cc57914a50a5d4398bf325c12c8786617abb4f26eca6f8aa9712d
- samples: 105
- current: 2026-12-02
- k_context: 5
- k_retrieve: 10
- k_candidates: 30
- bootstrap: {'resamples': 1000, 'seed': 0}
- created_at: 2026-12-08T01:30:20+00:00

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 1.00 [1.00, 1.00] n=35 | 0.80 [0.70, 0.90] n=35 | 0.91 [0.83, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.97 [0.91, 1.00] n=35 | 0.89 [0.79, 0.97] n=35 | 1.00 [1.00, 1.00] n=35 | - | - | - |
| B | 0.89 [0.79, 1.00] n=28 | 0.88 [0.74, 0.98] n=26 | 0.86 [0.71, 0.96] n=28 | 0.93 [0.82, 1.00] n=28 | 0.93 [0.82, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.86 [0.74, 0.96] n=28 | 1.00 [1.00, 1.00] n=28 | - | - | - |
| C | 0.62 [0.38, 0.85] n=13 | 0.87 [0.74, 1.00] n=13 | 0.73 [0.62, 0.85] n=13 | 0.85 [0.62, 1.00] n=13 | 0.73 [0.62, 0.85] n=13 | 0.85 [0.73, 0.96] n=13 | 0.96 [0.88, 1.00] n=13 | 0.53 [0.35, 0.72] n=13 | - | - | - |
| D | - | 0.85 [0.70, 0.97] n=18 | 0.94 [0.83, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 0.94 [0.86, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=11 | - | - | - | 1.00 [1.00, 1.00] n=11 | - | - | - |
| colloquial | 0.80 [0.60, 0.95] n=20 | 0.77 [0.61, 0.91] n=22 | 0.78 [0.63, 0.93] n=23 | 0.91 [0.78, 1.00] n=23 | 0.83 [0.67, 0.96] n=23 | 0.91 [0.78, 1.00] n=23 | 0.67 [0.52, 0.82] n=23 | 0.90 [0.78, 1.00] n=23 | - | - | - |
| all | 0.89 [0.82, 0.96] n=76 | 0.84 [0.78, 0.90] n=92 | 0.88 [0.82, 0.93] n=94 | 0.96 [0.92, 0.99] n=105 | 0.92 [0.87, 0.96] n=94 | 0.96 [0.92, 0.99] n=94 | 0.90 [0.85, 0.95] n=94 | 0.94 [0.90, 0.98] n=105 | 0.73 [0.50, 0.93] n=105 | 1.00 [1.00, 1.00] n=105 | n=0 |
