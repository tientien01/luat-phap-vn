# Eval report AMINI-dev-20261224T142017Z

- config: AMINI
- split: dev
- commit: 0ff30f2fc3d40e5762899170f4c5c6057f916970
- dirty: True
- driver: draft-mini
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v2
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- repeat: 1
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 67, 'fallback_rate': 0.2835820895522388, 'fallback_reasons': {'tokens': 14, 'steps': 2, 'rejected': 3}, 'infra_errors': 0, 'forced_finish_share': 0.1791044776119403, 'blocked_numbers': 8, 'tool_steps_mean': 4.985074626865671, 'tool_errors': 19, 'failure_classes': {'finish_rejected': 2, 'not_picked': 1, 'fallback': 5}, 'usd_total': 0.4676, 'usd_per_agent_question': 0.00698, 'latency': {'fast': None, 'agent': {'p50': 8.497, 'p95': 20.69, 'n': 67}}, 'agent_stages_mean': {'llm': 7.152, 'tool': 1.576, 'check': 0.002, 'fallback': 1.696}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.81 [0.63, 0.96] n=27 | 0.86 [0.77, 0.94] n=25 | 0.89 [0.78, 0.98] n=27 | 1.00 [1.00, 1.00] n=27 | 0.96 [0.88, 1.00] n=12 | 1.00 [1.00, 1.00] n=12 | 0.88 [0.75, 1.00] n=12 | 0.36 [0.30, 0.42] n=12 | - | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | 0.95 [0.88, 1.00] n=40 | 0.70 [0.61, 0.81] n=7 | 0.80 [0.64, 0.93] n=7 | 0.86 [0.71, 1.00] n=7 | 1.00 [1.00, 1.00] n=7 | 0.82 [0.70, 0.93] n=40 | - | - | - |
| colloquial | 0.67 [0.33, 1.00] n=6 | 0.80 [0.60, 1.00] n=5 | 0.75 [0.42, 1.00] n=6 | 0.93 [0.81, 1.00] n=27 | 0.77 [0.60, 0.93] n=5 | 0.83 [0.63, 1.00] n=5 | 1.00 [1.00, 1.00] n=5 | 0.84 [0.52, 1.00] n=5 | 0.81 [0.62, 0.95] n=21 | - | - | - |
| all | 0.81 [0.63, 0.96] n=27 | 0.86 [0.77, 0.94] n=25 | 0.89 [0.78, 0.98] n=27 | 0.97 [0.93, 1.00] n=67 | 0.86 [0.78, 0.95] n=19 | 0.93 [0.86, 0.99] n=19 | 0.87 [0.76, 0.95] n=19 | 0.59 [0.46, 0.74] n=19 | 0.82 [0.70, 0.93] n=40 | 0.00 [0.00, 0.00] n=67 | - n=67 | n=0 |
