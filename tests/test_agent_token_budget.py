"""Token budget counts uncached tokens (Q8 A, round 4 of the Test-author).

Source: docs/plans/completed/m9a-agent-mcp.md "Step 6 detail" (Interface, Token
budget) and docs/product/agent.md §17.4 "Budget per question".
"""

from typing import Any

from agent_support import (
    FAST_PATH_TEXT,
    TEXT_LIGHT,
    fin_light,
    look,
    run_script,
)

from luatgt.agent.loop import AgentResult, Budget
from luatgt.llm import ToolReply


def _fell_back_on_tokens(result: AgentResult) -> bool:
    return (
        result.status == "fallback"
        and result.fallback_reason == "tokens"
        and result.fallback is not None
        and result.fallback.text == FAST_PATH_TEXT
    )


def _script(cached: int, n_lookups: int = 2) -> list[ToolReply]:
    kw: dict[str, Any] = {"pt": 12_000, "ct": 200, "cached": cached}
    return [look(**kw) for _ in range(n_lookups)] + [fin_light(**kw)]


# Criterion 1: prompt tokens served from the cache are not counted.
def test_cached_prompt_tokens_do_not_count() -> None:
    # old sum: 3 x 12_200 = 36_600 > 30_000; new: 3 x 2_200 = 6_600
    _, result = run_script(_script(cached=10_000))
    assert result.status == "answer"
    assert result.fallback_reason is None
    assert result.text == TEXT_LIGHT


def test_same_script_without_cache_falls_back_on_tokens() -> None:
    _, result = run_script(_script(cached=0))
    assert _fell_back_on_tokens(result)


# Criterion 2: uncached tokens still count.
def test_large_uncached_tokens_exceed_the_budget() -> None:
    # 11_200 uncached + 200 completion per call; a little cache does not save it
    kw: dict[str, Any] = {"pt": 12_000, "ct": 200, "cached": 1_000}
    rig, result = run_script([look(**kw), look(**kw), look(**kw), fin_light(**kw)])
    assert _fell_back_on_tokens(result)
    assert len(rig.snaps) <= 3


def test_one_call_over_the_budget_on_uncached_tokens_stops_after_it() -> None:
    rig, result = run_script([look(pt=29_000, ct=2_000, cached=500), fin_light()])
    assert _fell_back_on_tokens(result)
    assert len(rig.snaps) == 1


# Criterion 3: the pre-call estimate (observable outcome only: fallback reason
# and number of driver calls; the exact estimate is internal).
def test_estimate_after_a_cached_call_is_only_the_new_text() -> None:
    # used = 4_500 - 4_000 + 100 = 600. Old estimate (last prompt + text) would
    # exceed 5_000; the new text alone fits.
    rig, result = run_script(
        [
            look(pt=4_500, ct=100, cached=4_000),
            fin_light(pt=4_600, ct=100, cached=4_000),
        ],
        budget=Budget(tokens=5_000),
    )
    assert result.status == "answer"
    assert len(rig.snaps) == 2


def test_estimate_after_an_uncached_call_includes_the_last_prompt() -> None:
    # used = 4_600 <= 5_000 after the call, but 4_600 + last prompt 4_500 > 5_000
    rig, result = run_script(
        [look(pt=4_500, ct=100, cached=0), fin_light(pt=4_600, ct=100)],
        budget=Budget(tokens=5_000),
    )
    assert _fell_back_on_tokens(result)
    assert len(rig.snaps) == 1  # the second call was never sent


# Criterion 4: usage keeps its four sums, cached tokens included.
def test_usage_sums_are_unchanged() -> None:
    _, result = run_script(
        [
            look(pt=12_000, ct=200, cached=10_000),
            fin_light(pt=12_500, ct=300, cached=11_000),
        ]
    )
    assert result.status == "answer"
    assert result.usage["prompt_tokens"] == 24_500
    assert result.usage["completion_tokens"] == 500
    assert result.usage["cached_tokens"] == 21_000
    assert result.usage["llm_calls"] == 2


# Criterion 5: with cached_tokens 0 everywhere, behavior is today's.
def test_without_cache_behaves_as_before() -> None:
    rig, result = run_script([look(pt=29_000, ct=2_000), fin_light()])
    assert _fell_back_on_tokens(result)
    assert len(rig.snaps) == 1
    rig, result = run_script([look(pt=20_000, ct=100), fin_light()])
    assert _fell_back_on_tokens(result)
    assert len(rig.snaps) == 1
    rig, result = run_script([look(pt=5_000, ct=100), fin_light(pt=6_000)])
    assert result.status == "answer"
    assert len(rig.snaps) == 2
