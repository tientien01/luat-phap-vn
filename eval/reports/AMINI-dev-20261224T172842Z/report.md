# Eval report AMINI-dev-20261224T172842Z

- config: AMINI
- split: dev
- commit: 68d03649e5f985989ce16f156ebef5c2751682df
- dirty: True
- driver: draft-mini
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v7
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- repeat: 3
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 27, 'fallback_rate': 0.07407407407407407, 'fallback_reasons': {'rejected': 1, 'tokens': 1}, 'infra_errors': 0, 'forced_finish_share': 0.037037037037037035, 'blocked_numbers': 4, 'tool_steps_mean': 3.7037037037037037, 'tool_errors': 3, 'failure_classes': {}, 'usd_total': 0.1426, 'usd_per_agent_question': 0.00528, 'latency': {'fast': None, 'agent': {'p50': 7.248, 'p95': 25.192, 'n': 27}}, 'agent_stages_mean': {'llm': 7.78, 'tool': 2.705, 'check': 0.004, 'fallback': 0.01}}
- consistency: {'pass^1': 0.679, 'pass^2': 0.5802, 'pass^3': 0.5185}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.67 [0.48, 0.85] n=27 | 0.78 [0.66, 0.88] n=27 | 0.91 [0.80, 0.98] n=27 | 1.00 [1.00, 1.00] n=27 | 0.75 [0.50, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 0.75 [0.50, 1.00] n=2 | 0.30 [0.20, 0.40] n=2 | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | - | - | - | - | - | - | - | - |
| colloquial | 0.67 [0.33, 1.00] n=6 | 0.74 [0.50, 0.94] n=6 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.20 [0.20, 0.20] n=1 | - | - | - |
| all | 0.67 [0.48, 0.85] n=27 | 0.78 [0.66, 0.88] n=27 | 0.91 [0.80, 0.98] n=27 | 1.00 [1.00, 1.00] n=27 | 0.75 [0.50, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 0.75 [0.50, 1.00] n=2 | 0.30 [0.20, 0.40] n=2 | - n=27 | - n=27 | n=0 |
