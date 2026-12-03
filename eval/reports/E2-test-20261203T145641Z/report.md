# Eval report E2-test-20261203T145641Z

- config: E2
- split: test
- commit: 988aa587bafcc30d4301be018aafd946e9fdbe7a
- dirty: True
- chat_model: answer-main
- embedder: BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181#max2048
- reranker: None
- usage: {'calls': 62, 'prompt_tokens': 88240, 'completion_tokens': 5321}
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
- created_at: 2026-12-03T14:56:41+00:00
- rescored: {'commit': 'c6c0be1508c9b1f5820fd38cc241dfdeac2d4bc7', 'dirty': True, 'at': '2026-12-03T19:07:42+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.90 [0.75, 1.00] n=20 | 0.80 [0.60, 0.95] n=20 | 0.80 [0.60, 0.95] n=20 | 1.00 [1.00, 1.00] n=20 | 0.85 [0.70, 1.00] n=20 | 0.90 [0.75, 1.00] n=20 | 0.60 [0.44, 0.77] n=20 | 0.41 [0.33, 0.52] n=20 | - | - | - |
| B | 0.76 [0.53, 0.94] n=17 | 0.82 [0.65, 1.00] n=17 | 0.82 [0.65, 1.00] n=17 | 1.00 [1.00, 1.00] n=17 | 0.76 [0.53, 0.94] n=17 | 0.88 [0.71, 1.00] n=17 | 0.55 [0.38, 0.74] n=17 | 0.34 [0.29, 0.40] n=17 | - | - | - |
| C | 0.78 [0.44, 1.00] n=9 | 0.89 [0.67, 1.00] n=9 | 0.83 [0.56, 1.00] n=9 | 1.00 [1.00, 1.00] n=9 | 0.83 [0.56, 1.00] n=9 | 0.89 [0.72, 1.00] n=9 | 0.77 [0.56, 1.00] n=9 | 0.31 [0.23, 0.38] n=9 | - | - | - |
| D | - | 0.66 [0.43, 0.90] n=10 | 0.90 [0.70, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 0.80 [0.59, 1.00] n=10 | 0.75 [0.66, 0.84] n=10 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=6 | - | - | - | 0.47 [0.30, 0.58] n=6 | - | - | - |
| colloquial | 0.40 [0.10, 0.70] n=10 | 0.51 [0.25, 0.77] n=13 | 0.58 [0.31, 0.85] n=13 | 1.00 [1.00, 1.00] n=13 | 0.58 [0.31, 0.85] n=13 | 0.69 [0.46, 0.92] n=13 | 0.47 [0.24, 0.72] n=13 | 0.37 [0.28, 0.48] n=13 | - | - | - |
| all | 0.83 [0.72, 0.93] n=46 | 0.80 [0.69, 0.89] n=56 | 0.83 [0.73, 0.92] n=56 | 1.00 [1.00, 1.00] n=62 | 0.85 [0.75, 0.94] n=56 | 0.91 [0.83, 0.98] n=56 | 0.65 [0.55, 0.75] n=56 | 0.44 [0.39, 0.49] n=62 | 1.00 [1.00, 1.00] n=62 | 1.00 [1.00, 1.00] n=62 | n=0 |
