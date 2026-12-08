# Eval report E3-test-20261208T012721Z

- config: E3
- split: test
- commit: 9496940d589ec5acf42d2dfac150942fa29deac1
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048
- reranker: None
- usage: {'calls': 105, 'prompt_tokens': 148859, 'completion_tokens': 7997}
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
- created_at: 2026-12-08T01:27:21+00:00

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.91 [0.80, 1.00] n=35 | 0.86 [0.74, 0.97] n=35 | 0.86 [0.74, 0.97] n=35 | 1.00 [1.00, 1.00] n=35 | 0.86 [0.74, 0.97] n=35 | 0.91 [0.83, 1.00] n=35 | 0.85 [0.74, 0.95] n=35 | 1.00 [1.00, 1.00] n=35 | - | - | - |
| B | 0.89 [0.79, 1.00] n=28 | 0.89 [0.74, 1.00] n=27 | 0.86 [0.71, 0.96] n=28 | 0.96 [0.89, 1.00] n=28 | 0.86 [0.71, 0.96] n=28 | 0.96 [0.86, 1.00] n=28 | 0.78 [0.65, 0.91] n=28 | 1.00 [1.00, 1.00] n=28 | - | - | - |
| C | 0.69 [0.46, 0.92] n=13 | 0.88 [0.73, 1.00] n=13 | 0.73 [0.58, 0.88] n=13 | 0.92 [0.77, 1.00] n=13 | 0.73 [0.58, 0.88] n=13 | 0.81 [0.69, 0.92] n=13 | 0.90 [0.74, 1.00] n=13 | 0.57 [0.42, 0.73] n=13 | - | - | - |
| D | - | 0.80 [0.63, 0.94] n=18 | 0.89 [0.72, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 0.91 [0.81, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=11 | - | - | - | 1.00 [1.00, 1.00] n=11 | - | - | - |
| colloquial | 0.60 [0.40, 0.80] n=20 | 0.59 [0.36, 0.77] n=22 | 0.54 [0.35, 0.74] n=23 | 0.91 [0.78, 1.00] n=23 | 0.59 [0.39, 0.78] n=23 | 0.85 [0.70, 0.96] n=23 | 0.54 [0.37, 0.71] n=23 | 0.90 [0.79, 1.00] n=23 | - | - | - |
| all | 0.87 [0.79, 0.93] n=76 | 0.86 [0.79, 0.92] n=93 | 0.85 [0.77, 0.91] n=94 | 0.98 [0.95, 1.00] n=105 | 0.87 [0.80, 0.93] n=94 | 0.93 [0.88, 0.97] n=94 | 0.85 [0.78, 0.91] n=94 | 0.95 [0.91, 0.98] n=105 | 0.85 [0.62, 1.00] n=105 | 1.00 [1.00, 1.00] n=105 | n=0 |
