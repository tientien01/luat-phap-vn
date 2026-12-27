# Eval report AMINI-dev-20261224T135605Z

- config: AMINI
- split: dev
- commit: 8d7605992806123bfe0c2b859b27f0a3d9894da9
- dirty: True
- driver: draft-mini
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v1
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- repeat: 1
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 67, 'fallback_rate': 0.11940298507462686, 'fallback_reasons': {'tokens': 4, 'rejected': 4}, 'infra_errors': 0, 'forced_finish_share': 0.08955223880597014, 'blocked_numbers': 12, 'tool_steps_mean': 4.776119402985074, 'tool_errors': 11, 'failure_classes': {'finish_rejected': 3, 'gold_not_in_candidates': 3, 'not_picked': 3, 'fallback': 1}, 'usd_total': 0.4249, 'usd_per_agent_question': 0.00634, 'latency': {'fast': None, 'agent': {'p50': 14.173, 'p95': 28.836, 'n': 67}}, 'agent_stages_mean': {'llm': 8.958, 'tool': 3.374, 'check': 0.004, 'fallback': 0.792}}
- rescored: {'commit': 'ab04ec14b1d1d90e0a1b6fce97ac82cb8d117b5f', 'dirty': True, 'at': '2026-12-24T14:19:33+00:00'}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.52 [0.33, 0.70] n=27 | 0.83 [0.69, 0.93] n=27 | 0.91 [0.80, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=4 | 1.00 [1.00, 1.00] n=4 | 0.88 [0.62, 1.00] n=4 | 0.33 [0.25, 0.40] n=4 | - | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | 1.00 [1.00, 1.00] n=40 | 0.85 [0.71, 1.00] n=4 | 0.85 [0.71, 1.00] n=4 | 1.00 [1.00, 1.00] n=4 | 1.00 [1.00, 1.00] n=4 | 0.78 [0.65, 0.90] n=40 | - | - | - |
| colloquial | 0.67 [0.33, 1.00] n=6 | 0.69 [0.36, 0.94] n=6 | 0.83 [0.50, 1.00] n=6 | 1.00 [1.00, 1.00] n=27 | 0.92 [0.75, 1.00] n=4 | 0.92 [0.75, 1.00] n=4 | 1.00 [1.00, 1.00] n=4 | 0.65 [0.30, 1.00] n=4 | 0.76 [0.57, 0.90] n=21 | - | - | - |
| all | 0.52 [0.33, 0.70] n=27 | 0.83 [0.69, 0.93] n=27 | 0.91 [0.80, 1.00] n=27 | 1.00 [1.00, 1.00] n=67 | 0.93 [0.83, 1.00] n=8 | 0.93 [0.83, 1.00] n=8 | 0.94 [0.81, 1.00] n=8 | 0.66 [0.41, 0.90] n=8 | 0.78 [0.65, 0.90] n=40 | - n=67 | - n=67 | n=0 |
