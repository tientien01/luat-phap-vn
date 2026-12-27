"""Agent `force_finish` switch (dev ablation of the forced `finish` choice).

Source: docs/plans/completed/m9a-agent-mcp.md "Step 6 detail" (Interface:
`Agent(..., force_finish: bool = True)`; Design: ablation forced `finish`
on/off) and docs/product/agent.md 17.4. Fixtures: tests/agent_support.py.
"""

from agent_support import FORCED, Rig, run_script, search


def test_force_finish_false_never_sends_forced_choice() -> None:
    rig = Rig().start([search(n) for n in range(1, 13)], force_finish=False)
    result = rig.run()
    assert result.status == "fallback"
    assert result.fallback_reason == "steps"
    assert len(rig.driver.calls) >= 8  # the budget, not a forced finish, ended it
    assert all(c.tool_choice != FORCED for c in rig.driver.calls)


def test_force_finish_default_forces_finish_on_last_step() -> None:
    rig, result = run_script([search(n) for n in range(1, 13)])
    assert result.status == "fallback"
    assert any(c.tool_choice == FORCED for c in rig.driver.calls)
    assert rig.driver.calls[7].tool_choice == FORCED
