"""Long-short portfolios that use only information available at the time."""
import numpy as np
import pandas as pd

from .config import (BENCHMARK, BORROW_PER_YEAR, COMMISSION, HEDGE_COST, SPREADS,
                     THRESHOLD_MIN_RELEASES, THRESHOLD_WINDOW_DAYS)
from .stats import t_stat


def sharpe(daily: pd.Series) -> float:
    return float(daily.mean() / daily.std() * np.sqrt(252))


def tercile_side(events: pd.DataFrame, signal: str) -> np.ndarray:
    """+1 / -1 / 0 for the top, bottom and middle third of the signal.

    Cut-offs come from releases in the 365 days before the reaction day, never from the same day.
    `events` must be sorted by reaction_day.
    """
    value = events[signal].values
    day = events["reaction_day"].values.astype("datetime64[D]")
    start = np.searchsorted(day, day - np.timedelta64(THRESHOLD_WINDOW_DAYS, "D"), side="left")
    stop = np.searchsorted(day, day, side="left")
    side = np.zeros(len(events))
    for i in range(len(events)):
        past = value[start[i]:stop[i]]
        past = past[~np.isnan(past)]
        if len(past) < THRESHOLD_MIN_RELEASES or np.isnan(value[i]):
            continue
        low, high = np.percentile(past, [33.3, 66.7])
        side[i] = 1 if value[i] >= high else (-1 if value[i] <= low else 0)
    return side


def intraday_long_short(events: pd.DataFrame, signal: str, spreads=SPREADS, size: float = 0.02) -> pd.DataFrame:
    """Buy at the open of the reaction day, sell at its close, hedged with the benchmark."""
    ev = events[events["outside_hours"] & events["ret_open_close"].notna()]
    ev = ev.sort_values("reaction_day", kind="stable").reset_index(drop=True)
    side = tercile_side(ev, signal)
    calendar = pd.bdate_range(ev["reaction_day"].min(), ev["reaction_day"].max())
    trades, side = ev[side != 0], side[side != 0]
    rows = []
    for spread in spreads:
        net = side * trades["ret_open_close"] - 2 * (COMMISSION + spread)
        daily = (net * size).groupby(trades["reaction_day"]).sum().reindex(calendar).fillna(0)
        rows.append(dict(signal=signal, spread_bp=spread * 1e4, trades=len(trades),
                         net_bp_per_trade=net.mean() * 1e4, t=t_stat(net), sharpe=sharpe(daily)))
    return pd.DataFrame(rows)


def multi_day_long_short(events: pd.DataFrame, close: pd.DataFrame, signal: str, days: int = 20,
                         size: float = 0.01) -> pd.Series:
    """Enter at the close of the reaction day, hold `days` trading days, hedge the net exposure.

    Returns daily profit after commission and borrowing cost. Needs the daily price panel, so it
    cannot be recomputed from the event file alone.
    """
    ev = events.sort_values("reaction_day", kind="stable").reset_index(drop=True)
    side = tercile_side(ev, signal)
    returns = close.pct_change(fill_method=None).fillna(0)
    weights = np.zeros(close.shape)
    row = close.index.get_indexer(ev["reaction_day"])
    col = close.columns.get_indexer(ev["ticker"])
    for i in np.flatnonzero(side):
        weights[row[i] + 1:row[i] + 1 + days, col[i]] += side[i] * size
    weights = pd.DataFrame(weights, index=close.index, columns=close.columns)
    net = weights.sum(axis=1)
    profit = (weights * returns).sum(axis=1) - net * returns[BENCHMARK]
    cost = (weights.diff().abs().sum(axis=1) * COMMISSION + net.diff().abs() * HEDGE_COST
            + (-weights.clip(upper=0)).sum(axis=1) * BORROW_PER_YEAR / 252)
    return (profit - cost)[ev["reaction_day"].min() + pd.Timedelta(days=400):]
