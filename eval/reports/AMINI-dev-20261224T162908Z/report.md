# Eval report AMINI-dev-20261224T162908Z

- config: AMINI
- split: dev
- commit: 0d9140db2993e42f43ae9b5753c89b65a4be0f6f
- dirty: True
- driver: draft-mini
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v4
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- repeat: 3
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 27, 'fallback_rate': 0.2222222222222222, 'fallback_reasons': {'rejected': 6}, 'infra_errors': 0, 'forced_finish_share': 0.7777777777777778, 'blocked_numbers': 7, 'tool_steps_mean': 7.518518518518518, 'tool_errors': 16, 'failure_classes': {}, 'usd_total': 0.1503, 'usd_per_agent_question': 0.00557, 'latency': {'fast': None, 'agent': {'p50': 0.08, 'p95': 0.332, 'n': 27}}, 'agent_stages_mean': {'llm': 0.001, 'tool': 0.093, 'check': 0.001, 'fallback': 0.042}}
- consistency: {'pass^1': 0.8642, 'pass^2': 0.8395, 'pass^3': 0.8148}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.89 [0.74, 1.00] n=27 | 0.83 [0.70, 0.94] n=27 | 0.93 [0.81, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 0.75 [0.58, 0.92] n=6 | 0.33 [0.27, 0.38] n=6 | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | - | - | - | - | - | - | - | - |
| colloquial | 0.83 [0.50, 1.00] n=6 | 0.83 [0.50, 1.00] n=6 | 0.83 [0.50, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | - | - | - | - | - | - | - |
| all | 0.89 [0.74, 1.00] n=27 | 0.83 [0.70, 0.94] n=27 | 0.93 [0.81, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 0.75 [0.58, 0.92] n=6 | 0.33 [0.27, 0.38] n=6 | - n=27 | - n=27 | n=0 |
