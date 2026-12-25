"""What is left if you trade minutes after the filing instead of waiting for the open?"""
import numpy as np
import pandas as pd

from .config import (AFTER_HOURS_COST, BENCHMARK, ENTRY_DELAY_MIN, ENTRY_LATEST_MIN, HOLDOUT_START)
from .stats import t_stat

OPEN = pd.Timedelta(hours=9.5)
LAST_BAR = pd.Timedelta(hours=15.5)


def entry_returns(events: pd.DataFrame, bars: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Return from the first extended-hours bar after a filing to the regular open and close.

    `bars` maps ticker -> hourly bars including pre- and post-market (columns Open, Close; index =
    start of the bar, New York time). Everything is in excess of the benchmark over the same bars.
    """
    bench = bars[BENCHMARK]
    rows = []
    for ev in events[events["outside_hours"]].itertuples():
        own = bars.get(ev.ticker)
        if own is None:
            continue
        opening, closing = ev.reaction_day + OPEN, ev.reaction_day + LAST_BAR
        window = own[(own.index >= ev.released_et + pd.Timedelta(minutes=ENTRY_DELAY_MIN))
                     & (own.index <= ev.released_et + pd.Timedelta(minutes=ENTRY_LATEST_MIN))
                     & (own.index < opening)]
        if window.empty:
            continue
        entry = window.index[0]
        if entry not in bench.index or any(t not in b.index for t in (opening, closing) for b in (own, bench)):
            continue
        own_in, bench_in = window["Open"].iloc[0], bench.at[entry, "Open"]
        rows.append(dict(
            accession=ev.accession, ticker=ev.ticker, reaction_day=ev.reaction_day, tone=ev.tone,
            entry_delay_min=(entry - ev.released_et).total_seconds() / 60,
            ret_entry_to_open=np.log(own.at[opening, "Open"] / own_in) - np.log(bench.at[opening, "Open"] / bench_in),
            ret_entry_to_close=np.log(own.at[closing, "Close"] / own_in) - np.log(bench.at[closing, "Close"] / bench_in),
        ))
    return pd.DataFrame(rows)


def daily_long_short(trades: pd.DataFrame, side: str, target: str) -> pd.Series:
    """Average gross return of the day's long and short trades, one number per reaction day."""
    use = trades[trades[side] != 0]
    return (use[side] * use[target]).groupby(use["reaction_day"]).mean()


def holdout_table(trades: pd.DataFrame) -> pd.DataFrame:
    """Same rule before and after the holdout date; the rule was fixed before the holdout was opened."""
    rows = []
    before = trades["reaction_day"] < HOLDOUT_START
    for sample, use in (("2025-01 to 2026-03 (seen)", trades[before]), ("2026-04 to 2026-12 (holdout)", trades[~before])):
        for signal in ("tone", "tone_change"):
            for target in ("ret_entry_to_open", "ret_entry_to_close"):
                daily = daily_long_short(use, f"side_{signal}", target)
                half_width = 1.96 * daily.std() / np.sqrt(len(daily))
                rows.append(dict(
                    sample=sample, signal=signal, target=target, trades=int((use[f"side_{signal}"] != 0).sum()),
                    days=len(daily), gross_bp_per_day=daily.mean() * 1e4, t=t_stat(daily),
                    ci_low_bp=(daily.mean() - half_width) * 1e4, ci_high_bp=(daily.mean() + half_width) * 1e4,
                    net_bp_per_day=(daily.mean() - AFTER_HOURS_COST) * 1e4))
    return pd.DataFrame(rows)
