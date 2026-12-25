"""The numbers quoted in the README must follow from the files in data/."""
import pytest

from earnings_tone.reproduce import load
from earnings_tone.stats import monthly_ic, t_stat


@pytest.fixture(scope="module")
def us():
    return load("us_events")


def test_sample(us):
    assert len(us) == 18561
    assert us["ticker"].nunique() == 514
    assert us["accession"].is_unique
    # Filing times were converted from UTC: most must fall just after the close or before the open.
    assert us["outside_hours"].mean() > 0.9


@pytest.mark.parametrize("signal, window, ic, t", [
    ("tone_change", "ret_gap", 0.104, 10.3),
    ("tone_change", "ret_open_close", -0.007, -0.7),
    ("tone_change", "ret_after20", -0.005, -0.5),
    ("tone", "ret_gap", 0.059, 5.6),
    ("tone", "ret_after20", -0.008, -0.6),
    ("eps_surprise", "ret_gap", 0.096, 8.1),
    ("eps_surprise", "ret_after60", 0.031, 2.8),
])
def test_information_coefficients(us, signal, window, ic, t):
    series = monthly_ic(us, signal, window)
    assert series.mean() == pytest.approx(ic, abs=0.0006)
    assert t_stat(series) == pytest.approx(t, abs=0.06)
