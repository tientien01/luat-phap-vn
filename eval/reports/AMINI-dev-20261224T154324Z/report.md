# Eval report AMINI-dev-20261224T154324Z

- config: AMINI
- split: dev
- commit: a6202f83188d6552068ba18499adf5bb2b1ec5aa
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
- system: {'router_accuracy': 1.0, 'agent_questions': 67, 'fallback_rate': 0.08955223880597014, 'fallback_reasons': {'rejected': 6}, 'infra_errors': 0, 'forced_finish_share': 0.31343283582089554, 'blocked_numbers': 9, 'tool_steps_mean': 5.268656716417911, 'tool_errors': 16, 'failure_classes': {'gold_not_in_candidates': 1, 'not_picked': 3}, 'usd_total': 0.3324, 'usd_per_agent_question': 0.00496, 'latency': {'fast': None, 'agent': {'p50': 0.06, 'p95': 4.68, 'n': 67}}, 'agent_stages_mean': {'llm': 0.684, 'tool': 0.062, 'check': 0.003, 'fallback': 0.008}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.89 [0.74, 1.00] n=27 | 0.83 [0.70, 0.94] n=27 | 0.93 [0.81, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 0.75 [0.58, 0.92] n=6 | 0.33 [0.27, 0.38] n=6 | - | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | 1.00 [1.00, 1.00] n=40 | - | - | - | - | 0.85 [0.75, 0.95] n=40 | - | - | - |
| colloquial | 0.83 [0.50, 1.00] n=6 | 0.83 [0.50, 1.00] n=6 | 0.83 [0.50, 1.00] n=6 | 1.00 [1.00, 1.00] n=27 | - | - | - | - | 0.86 [0.71, 1.00] n=21 | - | - | - |
| all | 0.89 [0.74, 1.00] n=27 | 0.83 [0.70, 0.94] n=27 | 0.93 [0.81, 1.00] n=27 | 1.00 [1.00, 1.00] n=67 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 0.75 [0.58, 0.92] n=6 | 0.33 [0.27, 0.38] n=6 | 0.85 [0.75, 0.95] n=40 | - n=67 | - n=67 | n=0 |
