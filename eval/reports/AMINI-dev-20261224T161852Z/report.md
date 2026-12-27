# Eval report AMINI-dev-20261224T161852Z

- config: AMINI
- split: dev
- commit: 0d9140db2993e42f43ae9b5753c89b65a4be0f6f
- dirty: True
- driver: draft-mini
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v5
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- repeat: 3
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 27, 'fallback_rate': 0.18518518518518517, 'fallback_reasons': {'rejected': 3, 'steps': 2}, 'infra_errors': 0, 'forced_finish_share': 0.7037037037037037, 'blocked_numbers': 4, 'tool_steps_mean': 7.666666666666667, 'tool_errors': 21, 'failure_classes': {}, 'usd_total': 0.1422, 'usd_per_agent_question': 0.00527, 'latency': {'fast': None, 'agent': {'p50': 0.124, 'p95': 0.347, 'n': 27}}, 'agent_stages_mean': {'llm': 0.001, 'tool': 0.124, 'check': 0.003, 'fallback': 0.03}}
- consistency: {'pass^1': 0.8395, 'pass^2': 0.7654, 'pass^3': 0.7037}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.78 [0.59, 0.93] n=27 | 0.92 [0.84, 0.99] n=27 | 0.98 [0.94, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=5 | 1.00 [1.00, 1.00] n=5 | 0.90 [0.70, 1.00] n=5 | 0.30 [0.22, 0.38] n=5 | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | - | - | - | - | - | - | - | - |
| colloquial | 0.83 [0.50, 1.00] n=6 | 0.89 [0.67, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.40 [0.40, 0.40] n=1 | - | - | - |
| all | 0.78 [0.59, 0.93] n=27 | 0.92 [0.84, 0.99] n=27 | 0.98 [0.94, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=5 | 1.00 [1.00, 1.00] n=5 | 0.90 [0.70, 1.00] n=5 | 0.30 [0.22, 0.38] n=5 | - n=27 | - n=27 | n=0 |
