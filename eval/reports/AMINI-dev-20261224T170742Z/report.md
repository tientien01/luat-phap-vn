# Eval report AMINI-dev-20261224T170742Z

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
- repeat: 3
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 27, 'fallback_rate': 0.07407407407407407, 'fallback_reasons': {'tokens': 1, 'steps': 1}, 'infra_errors': 0, 'forced_finish_share': 0.037037037037037035, 'blocked_numbers': 2, 'tool_steps_mean': 3.5925925925925926, 'tool_errors': 3, 'failure_classes': {}, 'usd_total': 0.1126, 'usd_per_agent_question': 0.00417, 'latency': {'fast': None, 'agent': {'p50': 10.115, 'p95': 22.125, 'n': 27}}, 'agent_stages_mean': {'llm': 6.592, 'tool': 5.312, 'check': 0.002, 'fallback': 0.009}}
- consistency: {'pass^1': 0.7778, 'pass^2': 0.716, 'pass^3': 0.6667}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.81 [0.63, 0.93] n=27 | 0.78 [0.65, 0.89] n=27 | 0.89 [0.76, 0.98] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 0.25 [0.20, 0.30] n=2 | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | - | - | - | - | - | - | - | - |
| colloquial | 0.67 [0.33, 1.00] n=6 | 0.69 [0.42, 0.94] n=6 | 0.83 [0.50, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.20 [0.20, 0.20] n=1 | - | - | - |
| all | 0.81 [0.63, 0.93] n=27 | 0.78 [0.65, 0.89] n=27 | 0.89 [0.76, 0.98] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 0.25 [0.20, 0.30] n=2 | - n=27 | - n=27 | n=0 |
