# Eval report AMINI-dev-20261224T143336Z

- config: AMINI
- split: dev
- commit: a29e16ed9faf60d554df8d00697d7270dfd34e64
- dirty: True
- driver: draft-mini
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v3
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- repeat: 1
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 67, 'fallback_rate': 0.31343283582089554, 'fallback_reasons': {'tokens': 17, 'steps': 2, 'rejected': 2}, 'infra_errors': 0, 'forced_finish_share': 0.11940298507462686, 'blocked_numbers': 7, 'tool_steps_mean': 4.626865671641791, 'tool_errors': 17, 'failure_classes': {'finish_rejected': 1, 'not_picked': 2, 'fallback': 7}, 'usd_total': 0.3969, 'usd_per_agent_question': 0.00592, 'latency': {'fast': None, 'agent': {'p50': 7.985, 'p95': 16.419, 'n': 67}}, 'agent_stages_mean': {'llm': 7.073, 'tool': 0.824, 'check': 0.002, 'fallback': 0.937}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.81 [0.67, 0.96] n=27 | 0.82 [0.71, 0.91] n=27 | 0.98 [0.94, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.92 [0.81, 1.00] n=13 | 0.32 [0.25, 0.41] n=13 | - | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | 0.90 [0.80, 0.97] n=40 | 0.68 [0.58, 0.78] n=8 | 0.75 [0.65, 0.86] n=8 | 0.88 [0.69, 1.00] n=8 | 1.00 [1.00, 1.00] n=8 | 0.70 [0.55, 0.82] n=40 | - | - | - |
| colloquial | 0.83 [0.50, 1.00] n=6 | 0.83 [0.61, 1.00] n=6 | 0.92 [0.75, 1.00] n=6 | 0.89 [0.74, 1.00] n=27 | 0.73 [0.53, 0.93] n=5 | 0.78 [0.62, 0.95] n=5 | 1.00 [1.00, 1.00] n=5 | 0.76 [0.52, 1.00] n=5 | 0.67 [0.48, 0.86] n=21 | - | - | - |
| all | 0.81 [0.67, 0.96] n=27 | 0.82 [0.71, 0.91] n=27 | 0.98 [0.94, 1.00] n=27 | 0.94 [0.88, 0.99] n=67 | 0.88 [0.79, 0.96] n=21 | 0.90 [0.83, 0.96] n=21 | 0.90 [0.81, 0.98] n=21 | 0.58 [0.43, 0.72] n=21 | 0.70 [0.55, 0.82] n=40 | 0.00 [0.00, 0.00] n=67 | - n=67 | n=0 |
