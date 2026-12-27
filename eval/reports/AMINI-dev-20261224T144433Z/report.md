# Eval report AMINI-dev-20261224T144433Z

- config: AMINI
- split: dev
- commit: e3e5b34049b8ebb4bd0e28a6f985482c3acfbc5b
- dirty: True
- driver: draft-mini
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v4
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- repeat: 1
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 67, 'fallback_rate': 0.208955223880597, 'fallback_reasons': {'tokens': 10, 'rejected': 4}, 'infra_errors': 0, 'forced_finish_share': 0.23880597014925373, 'blocked_numbers': 6, 'tool_steps_mean': 5.074626865671642, 'tool_errors': 16, 'failure_classes': {'fallback': 4, 'gold_not_in_candidates': 1, 'not_picked': 3}, 'usd_total': 0.3432, 'usd_per_agent_question': 0.00512, 'latency': {'fast': None, 'agent': {'p50': 8.896, 'p95': 16.0, 'n': 67}}, 'agent_stages_mean': {'llm': 8.334, 'tool': 0.528, 'check': 0.002, 'fallback': 0.471}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.89 [0.74, 1.00] n=27 | 0.80 [0.66, 0.90] n=27 | 0.93 [0.81, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=10 | 1.00 [1.00, 1.00] n=10 | 0.85 [0.70, 1.00] n=10 | 0.33 [0.27, 0.38] n=10 | - | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | 0.95 [0.88, 1.00] n=40 | 0.62 [0.42, 0.88] n=4 | 0.79 [0.58, 1.00] n=4 | 0.75 [0.50, 1.00] n=4 | 1.00 [1.00, 1.00] n=4 | 0.78 [0.65, 0.88] n=40 | - | - | - |
| colloquial | 0.83 [0.50, 1.00] n=6 | 0.78 [0.50, 1.00] n=6 | 0.83 [0.50, 1.00] n=6 | 0.93 [0.81, 1.00] n=27 | 0.70 [0.47, 0.93] n=5 | 0.83 [0.63, 1.00] n=5 | 0.80 [0.60, 1.00] n=5 | 0.84 [0.52, 1.00] n=5 | 0.71 [0.52, 0.90] n=21 | - | - | - |
| all | 0.89 [0.74, 1.00] n=27 | 0.80 [0.66, 0.90] n=27 | 0.93 [0.81, 1.00] n=27 | 0.97 [0.93, 1.00] n=67 | 0.89 [0.77, 1.00] n=14 | 0.94 [0.86, 1.00] n=14 | 0.82 [0.71, 0.93] n=14 | 0.52 [0.37, 0.68] n=14 | 0.78 [0.65, 0.88] n=40 | 0.00 [0.00, 0.00] n=67 | - n=67 | n=0 |
