import pytest


@pytest.fixture(autouse=True)
def _clean_tree(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test-split runs refuse a dirty tree; tests must not depend on the dev's tree."""
    if "real_dirty_check" not in request.keywords:
        monkeypatch.setattr("eval.run_eval._dirty", lambda: False)
