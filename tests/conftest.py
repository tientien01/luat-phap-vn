import os

import pytest

# deepeval loads `.env` on import, later than this file, and sets what is
# missing: a removed key comes back, a blank one stays blank. Without this, app
# tests send their fake asks to the real Langfuse project.
os.environ["LANGFUSE_PUBLIC_KEY"] = ""
os.environ["LANGFUSE_SECRET_KEY"] = ""


@pytest.fixture(autouse=True)
def _clean_tree(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test-split runs refuse a dirty tree; tests must not depend on the dev's tree."""
    if "real_dirty_check" not in request.keywords:
        monkeypatch.setattr("eval.run_eval._dirty", lambda: False)
