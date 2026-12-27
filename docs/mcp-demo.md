# MCP demo session

Recorded by `uv run python scripts/mcp_demo.py`: an SDK client starts `python -m luatgt.mcp` over stdio (as Claude Desktop does) and calls the tools for two motorbike violations on 2025-06-01, taking each behavior's first candidate. The first `verify_answer` accepts an answer whose amounts all come from tool results (the total included); the second rejects an amount no tool returned. Session time 18 s, model loading included.

Claude Desktop config (`claude_desktop_config.json`):

```json
{"mcpServers": {"luatgt": {"command": "uv", "args": ["run", "--directory", "<repo path>", "python", "-m", "luatgt.mcp"]}}}
```

### tools/list

resolve_date, search_provisions, lookup_violation, get_provision, compute_total_fine, verify_answer

### tools/call lookup_violation

Arguments:

```json
{
  "behaviors": [
    "không chấp hành hiệu lệnh của đèn tín hiệu giao thông",
    "không đội mũ bảo hiểm khi điều khiển xe mô tô"
  ],
  "vehicle_type": "motorbike",
  "as_of": "2025-06-01",
  "limit": 3
}
```

Result:

```json
{
  "result_id": "lookup_violation:ac22bf5613",
  "status": "ok",
  "data": {
    "results": [
      {
        "behavior": "không chấp hành hiệu lệnh của đèn tín hiệu giao thông",
        "status": "ok",
        "candidates": [
          {
            "result_id": "viol:168/2024/NĐ-CP#D7.K7.c@2025-01-01:motorbike",
            "provision_id": "168/2024/NĐ-CP#D7.K7.c",
            "citation": "điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP",
            "behavior_text": "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;",
            "vehicle_type": "motorbike",
            "fine_min": 4000000,
            "fine_max": 6000000,
            "points": 4,
            "suspension_min_months": null,
            "suspension_max_months": null,
            "other_penalties": [],
            "valid_from": "2025-01-01",
            "valid_to": null,
            "score": 0.9999
          },
          {
            "result_id": "viol:168/2024/NĐ-CP#D11.K1.b@2025-01-01:any",
            "provision_id": "168/2024/NĐ-CP#D11.K1.b",
            "citation": "điểm b khoản 1 Điều 11 Nghị định 168/2024/NĐ-CP",
            "behavior_text": "Không chấp hành hiệu lệnh hoặc chỉ dẫn của đèn tín hiệu, biển báo hiệu, vạch kẻ đường, trừ hành vi vi phạm quy định tại khoản 3 Điều này;",
            "vehicle_type": null,
            "fine_min": 150000,
            "fine_max": 250000,
            "points": null,
            "suspension_min_months": null,
            "suspension_max_months": null,
            "other_penalties": [],
            "valid_from": "2025-01-01",
            "valid_to": null,
            "score": 0.9842
          },
          {
            "result_id": "viol:168/2024/NĐ-CP#D7.K7.d@2025-01-01:motorbike",
            "provision_id": "168/2024/NĐ-CP#D7.K7.d",
            "citation": "điểm d khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP",
            "behavior_text": "Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông;",
            "vehicle_type": "motorbike",
            "fine_min": 4000000,
            "fine_max": 6000000,
            "points": 4,
            "suspension_min_months": null,
            "suspension_max_months": null,
            "other_penalties": [],
            "valid_from": "2025-01-01",
            "valid_to": null,
            "score": 0.9557
          }
        ]
      },
      {
        "behavior": "không đội mũ bảo hiểm khi điều khiển xe mô tô",
        "status": "ok",
        "candidates": [
          {
            "result_id": "viol:168/2024/NĐ-CP#D7.K2.h@2025-01-01:motorbike",
            "provision_id": "168/2024/NĐ-CP#D7.K2.h",
            "citation": "điểm h khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP",
            "behavior_text": "Không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách khi điều khiển xe tham gia giao thông trên đường bộ;",
            "vehicle_type": "motorbike",
            "fine_min": 400000,
... (cut)
```

### tools/call compute_total_fine

Arguments:

```json
{
  "result_ids": [
    "viol:168/2024/NĐ-CP#D7.K7.c@2025-01-01:motorbike",
    "viol:168/2024/NĐ-CP#D7.K2.h@2025-01-01:motorbike"
  ],
  "as_of": "2025-06-01"
}
```

Result:

```json
{
  "result_id": "compute_total_fine:413e95fd09",
  "status": "ok",
  "data": {
    "fine_min": 4400000,
    "fine_max": 6600000,
    "points": 4,
    "rows": [
      {
        "result_id": "viol:168/2024/NĐ-CP#D7.K7.c@2025-01-01:motorbike",
        "provision_id": "168/2024/NĐ-CP#D7.K7.c",
        "citation": "điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP",
        "behavior_text": "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;",
        "vehicle_type": "motorbike",
        "fine_min": 4000000,
        "fine_max": 6000000,
        "points": 4,
        "suspension_min_months": null,
        "suspension_max_months": null,
        "other_penalties": [],
        "valid_from": "2025-01-01",
        "valid_to": null,
        "score": 1.0
      },
      {
        "result_id": "viol:168/2024/NĐ-CP#D7.K2.h@2025-01-01:motorbike",
        "provision_id": "168/2024/NĐ-CP#D7.K2.h",
        "citation": "điểm h khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP",
        "behavior_text": "Không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách khi điều khiển xe tham gia giao thông trên đường bộ;",
        "vehicle_type": "motorbike",
        "fine_min": 400000,
        "fine_max": 600000,
        "points": null,
        "suspension_min_months": null,
        "suspension_max_months": null,
        "other_penalties": [],
        "valid_from": "2025-01-01",
        "valid_to": null,
        "score": 1.0
      }
    ],
    "suspensions": [],
    "other_penalties": [],
    "no_fine": []
  },
  "provenance": [
    {
      "document_id": "168/2024/NĐ-CP",
      "provision_id": "168/2024/NĐ-CP#D7.K7.c",
      "citation": "điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP",
      "valid_from": "2025-01-01",
      "valid_to": null,
      "source_url": null
    },
    {
      "document_id": "168/2024/NĐ-CP",
      "provision_id": "168/2024/NĐ-CP#D7.K2.h",
      "citation": "điểm h khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP",
      "valid_from": "2025-01-01",
      "valid_to": null,
      "source_url": null
    }
  ],
  "hint": null
}
```

### tools/call verify_answer

Arguments:

```json
{
  "answer": "điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP: 4.000.000 – 6.000.000 đồng; điểm h khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP: 400.000 – 600.000 đồng. Tổng: 4.400.000 – 6.600.000 đồng.",
  "result_ids": [
    "viol:168/2024/NĐ-CP#D7.K7.c@2025-01-01:motorbike",
    "viol:168/2024/NĐ-CP#D7.K2.h@2025-01-01:motorbike"
  ],
  "as_of": "2025-06-01"
}
```

Result:

```json
{
  "result_id": "verify_answer:ea7a3784f8",
  "status": "ok",
  "data": {
    "ok": true,
    "problems": [],
    "citations": [
      "168/2024/NĐ-CP#D7.K7.c",
      "168/2024/NĐ-CP#D7.K2.h"
    ],
    "unresolved": []
  },
  "provenance": [
    {
      "document_id": "168/2024/NĐ-CP",
      "provision_id": "168/2024/NĐ-CP#D7.K7.c",
      "citation": "điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP",
      "valid_from": "2025-01-01",
      "valid_to": null,
      "source_url": null
    },
    {
      "document_id": "168/2024/NĐ-CP",
      "provision_id": "168/2024/NĐ-CP#D7.K2.h",
      "citation": "điểm h khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP",
      "valid_from": "2025-01-01",
      "valid_to": null,
      "source_url": null
    }
  ],
  "hint": null
}
```

### tools/call verify_answer

Arguments:

```json
{
  "answer": "điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP: 4.000.000 – 6.000.000 đồng; điểm h khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP: 400.000 – 600.000 đồng. Tổng: 4.400.000 – 6.600.000 đồng. Có thể phạt thêm 99.000.000 đồng.",
  "result_ids": [
    "viol:168/2024/NĐ-CP#D7.K7.c@2025-01-01:motorbike",
    "viol:168/2024/NĐ-CP#D7.K2.h@2025-01-01:motorbike"
  ],
  "as_of": "2025-06-01"
}
```

Result:

```json
{
  "result_id": "verify_answer:2e9c6236f9",
  "status": "ok",
  "data": {
    "ok": false,
    "problems": [
      "con số không có trong nguồn: 99,000,000 đồng"
    ],
    "citations": [
      "168/2024/NĐ-CP#D7.K7.c",
      "168/2024/NĐ-CP#D7.K2.h"
    ],
    "unresolved": []
  },
  "provenance": [
    {
      "document_id": "168/2024/NĐ-CP",
      "provision_id": "168/2024/NĐ-CP#D7.K7.c",
      "citation": "điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP",
      "valid_from": "2025-01-01",
      "valid_to": null,
      "source_url": null
    },
    {
      "document_id": "168/2024/NĐ-CP",
      "provision_id": "168/2024/NĐ-CP#D7.K2.h",
      "citation": "điểm h khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP",
      "valid_from": "2025-01-01",
      "valid_to": null,
      "source_url": null
    }
  ],
  "hint": null
}
```
