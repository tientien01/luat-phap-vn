"""Applied-as-of period label, API side.

Source: user decision 2026-12-08 (docs/plans/completed/m7-benchmark-release.md,
"Applied as of" label) and docs/product/api-ui.md (as_of_used / as_of_until).
"""

from dataclasses import replace
from datetime import date

import pytest

from luatgt.api.main import respond
from luatgt.generation.generate import Generated

TODAY = date(2026, 12, 8)
BASE = Generated(text="Phạt tiền.", ranked=(), context=())


def _resp(period: tuple[date, date] | None, **kw: object):
    return respond(replace(BASE, period=period, **kw), TODAY, "trace")


# Source: decision 2026-12-08, spans-more-than-one-day cases.
@pytest.mark.parametrize(
    ("period", "until"),
    [
        ((date(2009, 7, 1), date(2026, 12, 2)), date(2026, 12, 2)),
        ((date(2021, 3, 1), date(2021, 3, 31)), date(2021, 3, 31)),
    ],
)
def test_multi_day_period_sets_as_of_until(
    period: tuple[date, date], until: date
) -> None:
    r = _resp(period)
    assert r.as_of_used == period[0]
    assert r.as_of_until == until


# Source: decision 2026-12-08, single day -> None.
def test_single_day_period_has_no_as_of_until() -> None:
    d = date(2021, 5, 5)
    r = _resp((d, d))
    assert r.as_of_used == d
    assert r.as_of_until is None


# Source: decision 2026-12-08, no period -> today and None.
def test_no_period_uses_today_and_no_as_of_until() -> None:
    r = _resp(None)
    assert r.as_of_used == TODAY
    assert r.as_of_until is None


# Source: decision 2026-12-08, refusals follow the period too.
def test_refusal_still_follows_the_period() -> None:
    r = _resp((date(2021, 3, 1), date(2021, 3, 31)), text="KHÔNG TÌM THẤY QUY ĐỊNH")
    assert r.as_of_used == date(2021, 3, 1)
    assert r.as_of_until == date(2021, 3, 31)
