import numpy as np
import pandas as pd
import pytest

from earnings_tone.after_hours import entry_returns
from earnings_tone.events import build_events, reaction_index
from earnings_tone.finbert import tone_of_release
from earnings_tone.portfolios import tercile_side

DAYS = pd.bdate_range("2024-01-01", periods=120)


def test_reaction_day_rules():
    released = pd.Series(pd.to_datetime([
        "2024-01-03 07:00",    # before the open: same day
        "2024-01-03 15:59",    # during trading: same day
        "2024-01-03 16:00",    # after the close: next day
        "2024-01-05 17:00",    # Friday evening: Monday
        "2024-01-06 12:00",    # Saturday: Monday
    ]))
    got = DAYS[reaction_index(released, DAYS)].strftime("%m-%d").tolist()
    assert got == ["01-03", "01-03", "01-04", "01-08", "01-08"]


def make_events():
    flat = pd.DataFrame(100.0, index=DAYS, columns=["ABC", "SPY"])
    close, open_ = flat.copy(), flat.copy()
    close.iloc[60:, 0], open_.iloc[60:, 0] = 110.0, 110.0      # ABC opens 10% higher on day 60 and stays there
    close.iloc[60, 0] = 112.0                                  # ... with a small move during that day only
    evening_before = (DAYS[59] + pd.Timedelta(hours=16.5)).tz_localize("America/New_York").tz_convert("UTC")
    scores = pd.DataFrame(dict(ticker="ABC", accession="1", n_sentences=20, tone=0.4,
                               accepted_utc=[evening_before.strftime("%Y-%m-%dT%H:%M:%S.000Z")]))
    eps = pd.DataFrame(dict(ticker="ABC", quarter_end=pd.date_range("2020-03-31", periods=17, freq="QE"),
                            eps=np.r_[np.arange(16) % 5, 9.0]))
    return build_events(scores, close, open_, eps)


def test_event_returns():
    ev = make_events().iloc[0]
    assert ev["reaction_day"] == DAYS[60]
    assert ev["ret_gap"] == pytest.approx(np.log(1.10))
    assert ev["ret_open_close"] == pytest.approx(np.log(112 / 110))
    assert ev["ret_reaction"] == pytest.approx(np.log(1.12))
    assert ev["ret_after5"] == pytest.approx(np.log(110 / 112))
    assert np.isnan(ev["ret_after60"])                          # not enough days left


def test_thresholds_use_the_past_only():
    n = 700
    ev = pd.DataFrame(dict(reaction_day=pd.bdate_range("2020-01-01", periods=n // 2).repeat(2), x=np.linspace(0, 1, n)))
    side = tercile_side(ev, "x")
    assert (side[:300] == 0).all()                              # too little history
    assert (side[300:] == 1).all()                              # a rising series is always in the past's top third
    changed = ev.copy()
    changed.loc[500:, "x"] = -5.0
    assert (tercile_side(changed, "x")[:500] == side[:500]).all()


def test_after_hours_entry_waits_and_hedges():
    day = pd.Timestamp("2024-03-05")
    hours = [day + pd.Timedelta(hours=h) for h in (7, 8, 9.5, 15.5)]
    own = pd.DataFrame(dict(Open=[100, 104, 106, 108], Close=[104, 105, 107, 109.0]), index=hours)
    spy = pd.DataFrame(dict(Open=[50, 50, 51, 51], Close=[50, 50, 51, 51.0]), index=hours)
    ev = pd.DataFrame(dict(ticker=["ABC"], accession="1", tone=0.1, outside_hours=True, reaction_day=day,
                           released_et=day + pd.Timedelta(hours=6.9)))
    got = entry_returns(ev, {"ABC": own, "SPY": spy}).iloc[0]
    assert got["entry_delay_min"] == pytest.approx(66)          # the 07:00 bar starts too soon after 06:54
    assert got["ret_entry_to_open"] == pytest.approx(np.log(106 / 104) - np.log(51 / 50))
    assert got["ret_entry_to_close"] == pytest.approx(np.log(109 / 104) - np.log(51 / 50))


def test_tone_is_positive_minus_negative():
    got = tone_of_release(np.array([[0.9, 0.0], [0.1, 0.7]]))
    assert got["tone"] == pytest.approx(0.15)
    assert got["share_positive"] == got["share_negative"] == 0.5
