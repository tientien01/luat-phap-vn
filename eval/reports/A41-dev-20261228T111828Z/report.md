# Eval report A41-dev-20261228T111828Z

- config: A41
- split: dev
- commit: 3aad3c0f337784a9f6d6ad5a3e6b92142ab76380
- dirty: True
- driver: answer-main
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v10
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024#onnx-int8
- refuse_below: 0.5
- unlike_below: 0.5
- rerank_pool: 10
- budget_steps: 8
- repeat: 1
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 67, 'fallback_rate': 0.04477611940298507, 'fallback_reasons': {'steps': 1, 'rejected': 2}, 'infra_errors': 0, 'forced_finish_share': 0.11940298507462686, 'blocked_numbers': 6, 'tool_steps_mean': 4.2835820895522385, 'tool_errors': 16, 'failure_classes': {'gold_not_in_candidates': 1, 'not_picked': 2, 'finish_rejected': 2}, 'usd_total': 1.2002, 'usd_per_agent_question': 0.01791, 'latency': {'fast': None, 'agent': {'p50': 0.49, 'p95': 1.281, 'n': 67}}, 'agent_stages_mean': {'llm': 0.081, 'tool': 0.551, 'check': 0.003, 'fallback': 0.044}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.96 [0.89, 1.00] n=27 | 0.84 [0.77, 0.90] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.20 [0.20, 0.20] n=1 | - | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | 1.00 [1.00, 1.00] n=40 | 1.00 [1.00, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 0.75 [0.50, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 0.93 [0.82, 1.00] n=40 | - | - | - |
| colloquial | 0.83 [0.50, 1.00] n=6 | 0.86 [0.69, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 0.75 [0.50, 1.00] n=2 | 0.60 [0.20, 1.00] n=2 | 0.95 [0.86, 1.00] n=21 | - | - | - |
| all | 0.96 [0.89, 1.00] n=27 | 0.84 [0.77, 0.90] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=67 | 1.00 [1.00, 1.00] n=3 | 1.00 [1.00, 1.00] n=3 | 0.83 [0.50, 1.00] n=3 | 0.73 [0.20, 1.00] n=3 | 0.93 [0.82, 1.00] n=40 | - n=67 | - n=67 | n=0 |
