"""Record an MCP session against the stdio server (US-11 "recorded demo").

Starts `python -m luatgt.mcp` as a subprocess, as Claude Desktop would, then:
list tools, look up two behaviors, total them, verify an answer built from
the results. Writes the transcript to `docs/mcp-demo.md`.

    uv run python scripts/mcp_demo.py
"""

import json
import sys
import time
from pathlib import Path
from typing import Any

import anyio
from mcp import Client, StdioServerParameters

OUT = Path("docs/mcp-demo.md")
AS_OF = "2025-06-01"
# close to the decree's wording: a slang phrase ("vượt đèn đỏ") ranks a wrong
# record first today (step 4/6 ranking work); a client model reads all
# candidates, this script takes the first
BEHAVIORS = [
    "không chấp hành hiệu lệnh của đèn tín hiệu giao thông",
    "không đội mũ bảo hiểm khi điều khiển xe mô tô",
]


def _vnd(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def _block(title: str, args: Any, result: Any) -> str:
    shown = json.dumps(result, ensure_ascii=False, indent=2)
    if len(shown) > 3000:
        shown = shown[:3000] + "\n... (cut)"
    return (
        f"### {title}\n\nArguments:\n\n```json\n"
        f"{json.dumps(args, ensure_ascii=False, indent=2)}\n```\n\n"
        f"Result:\n\n```json\n{shown}\n```\n"
    )


async def run() -> str:
    params = StdioServerParameters(command=sys.executable, args=["-m", "luatgt.mcp"])
    parts: list[str] = []
    started = time.perf_counter()
    async with Client(params) as client:
        tools = await client.list_tools()
        names = [t.name for t in tools.tools]
        parts.append(f"### tools/list\n\n{', '.join(names)}\n")

        async def call(name: str, args: dict[str, Any]) -> dict[str, Any]:
            result = await client.call_tool(name, args)
            data: dict[str, Any] = result.structured_content or {}
            parts.append(_block(f"tools/call {name}", args, data))
            return data

        lookup = await call(
            "lookup_violation",
            {"behaviors": BEHAVIORS, "vehicle_type": "motorbike", "as_of": AS_OF,
             "limit": 3},
        )  # fmt: skip
        top = [r["candidates"][0] for r in lookup["data"]["results"] if r["candidates"]]
        ids = [c["result_id"] for c in top]
        total = await call("compute_total_fine", {"result_ids": ids, "as_of": AS_OF})
        t = total["data"]
        rows = "; ".join(
            f"{c['citation']}: {_vnd(c['fine_min'])} – {_vnd(c['fine_max'])} đồng"
            for c in top
        )
        answer = f"{rows}. Tổng: {_vnd(t['fine_min'])} – {_vnd(t['fine_max'])} đồng."
        await call(
            "verify_answer", {"answer": answer, "result_ids": ids, "as_of": AS_OF}
        )
        wrong = answer + " Có thể phạt thêm 99.000.000 đồng."
        await call(
            "verify_answer", {"answer": wrong, "result_ids": ids, "as_of": AS_OF}
        )
    seconds = time.perf_counter() - started
    head = (
        "# MCP demo session\n\n"
        "Recorded by `uv run python scripts/mcp_demo.py`: an SDK client starts "
        "`python -m luatgt.mcp` over stdio (as Claude Desktop does) and calls the "
        f"tools for two motorbike violations on {AS_OF}, taking each behavior's "
        "first candidate. The first `verify_answer` accepts an answer whose "
        "amounts all come from tool results (the total included); the second "
        "rejects an amount no tool returned. "
        f"Session time {seconds:.0f} s, model loading included.\n\n"
        "Claude Desktop config (`claude_desktop_config.json`):\n\n"
        "```json\n"
        '{"mcpServers": {"luatgt": {"command": "uv", "args": ["run", "--directory",'
        ' "<repo path>", "python", "-m", "luatgt.mcp"]}}}\n'
        "```\n\n"
    )
    return head + "\n".join(parts)


def main() -> None:
    text = anyio.run(run)
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
