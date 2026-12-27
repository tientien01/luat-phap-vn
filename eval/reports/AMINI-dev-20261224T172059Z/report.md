# Eval report AMINI-dev-20261224T172059Z

- config: AMINI
- split: dev
- commit: 68d03649e5f985989ce16f156ebef5c2751682df
- dirty: True
- driver: draft-mini
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v6
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- repeat: 1
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 40, 'fallback_rate': 0.0, 'fallback_reasons': {}, 'infra_errors': 0, 'forced_finish_share': 0.0, 'blocked_numbers': 4, 'tool_steps_mean': 4.275, 'tool_errors': 0, 'failure_classes': {'gold_not_in_candidates': 1, 'not_picked': 2}, 'usd_total': 0.1598, 'usd_per_agent_question': 0.004, 'latency': {'fast': None, 'agent': {'p50': 6.757, 'p95': 12.296, 'n': 40}}, 'agent_stages_mean': {'llm': 6.87, 'tool': 0.912, 'check': 0.004, 'fallback': 0.0}}

Cells: point [95% bootstrap CI] n.

| slice | total_fine_accuracy | refusal_correct | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|
| A | - | - | - | - | - |
| B | - | - | - | - | - |
| C | - | - | - | - | - |
| D | - | - | - | - | - |
| E | - | - | - | - | - |
| F | 0.88 [0.75, 0.97] n=40 | 1.00 [1.00, 1.00] n=40 | - | - | - |
| colloquial | 0.90 [0.76, 1.00] n=21 | 1.00 [1.00, 1.00] n=21 | - | - | - |
| all | 0.88 [0.75, 0.97] n=40 | 1.00 [1.00, 1.00] n=40 | - n=40 | - n=40 | n=0 |
