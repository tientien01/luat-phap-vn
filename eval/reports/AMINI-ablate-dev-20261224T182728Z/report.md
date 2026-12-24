# Eval report AMINI-ablate-dev-20261224T182728Z

- config: AMINI-ablate
- split: dev
- commit: 35ebc17d94b6895cd54a6c3fe246bc777e90bebd
- dirty: True
- driver: draft-mini
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v4
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- budget_steps: 15
- repeat: 3
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 27, 'fallback_rate': 0.14814814814814814, 'fallback_reasons': {'tokens': 1, 'format': 1, 'rejected': 2}, 'infra_errors': 0, 'forced_finish_share': 0.1111111111111111, 'blocked_numbers': 5, 'tool_steps_mean': 9.37037037037037, 'tool_errors': 24, 'failure_classes': {}, 'usd_total': 0.2258, 'usd_per_agent_question': 0.00836, 'latency': {'fast': None, 'agent': {'p50': 6.797, 'p95': 17.876, 'n': 27}}, 'agent_stages_mean': {'llm': 6.643, 'tool': 0.3, 'check': 0.003, 'fallback': 0.015}}
- consistency: {'pass^1': 0.8889, 'pass^2': 0.8272, 'pass^3': 0.7778}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.93 [0.81, 1.00] n=27 | 0.91 [0.81, 0.99] n=27 | 0.96 [0.89, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=4 | 1.00 [1.00, 1.00] n=4 | 0.88 [0.62, 1.00] n=4 | 0.30 [0.20, 0.40] n=4 | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | - | - | - | - | - | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=6 | 0.94 [0.83, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 0.30 [0.20, 0.40] n=2 | - | - | - |
| all | 0.93 [0.81, 1.00] n=27 | 0.91 [0.81, 0.99] n=27 | 0.96 [0.89, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=4 | 1.00 [1.00, 1.00] n=4 | 0.88 [0.62, 1.00] n=4 | 0.30 [0.20, 0.40] n=4 | - n=27 | - n=27 | n=0 |
