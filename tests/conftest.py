import os

import pytest

# deepeval's pytest plugin loads `.env`: without this, app tests send their
# fake asks to the real Langfuse project.
os.environ.pop("LANGFUSE_PUBLIC_KEY", None)
os.environ.pop("LANGFUSE_SECRET_KEY", None)


@pytest.fixture(autouse=True)
def _clean_tree(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test-split runs refuse a dirty tree; tests must not depend on the dev's tree."""
    if "real_dirty_check" not in request.keywords:
        monkeypatch.setattr("eval.run_eval._dirty", lambda: False)
