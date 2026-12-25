"""Join tone scores, prices and EPS into one row per earnings release."""
import numpy as np
import pandas as pd

from .config import (BENCHMARK, EPS_MATCH_DAYS, HORIZONS, MIN_SENTENCES, TONE_HISTORY,
                     TONE_HISTORY_MIN)


def reaction_index(released_et: pd.Series, days: pd.DatetimeIndex) -> np.ndarray:
    """Position of the first trading day whose close can reflect the release.

    Same day if the SEC accepted the filing before 16:00 New York time, else the next trading day.
    """
    day = released_et.dt.normalize()
    pos = days.searchsorted(day.values)
    same_day = days[np.minimum(pos, len(days) - 1)] == day.values
    return np.where((released_et.dt.hour >= 16).values & same_day, pos + 1, pos)


def standardized_surprise(eps: pd.DataFrame) -> pd.DataFrame:
    """SUE: EPS minus EPS a year earlier, over the standard deviation of the last 8 such changes."""
    parts = []
    for _, firm in eps.sort_values(["ticker", "quarter_end"]).groupby("ticker"):
        ends, values = firm["quarter_end"].values, firm["eps"].values
        change = np.full(len(firm), np.nan)
        for i, end in enumerate(ends):
            year_ago = np.where((ends > end - np.timedelta64(380, "D")) & (ends < end - np.timedelta64(350, "D")))[0]
            if len(year_ago):
                change[i] = values[i] - values[year_ago[0]]
        change = pd.Series(change, index=firm.index)
        spread = change.rolling(8, min_periods=4).std().shift(1)
        parts.append(firm.assign(eps_surprise=change / spread))
    if not parts:
        return pd.DataFrame(columns=["ticker", "quarter_end", "eps_surprise"])
    return pd.concat(parts).dropna(subset=["eps_surprise"])[["ticker", "quarter_end", "eps_surprise"]]


def build_events(scores: pd.DataFrame, close: pd.DataFrame, open_: pd.DataFrame, eps: pd.DataFrame) -> pd.DataFrame:
    """One row per release: tone, tone change, EPS surprise and returns in excess of the benchmark."""
    ev = scores[(scores["n_sentences"] >= MIN_SENTENCES) & scores["ticker"].isin(close.columns)].copy()
    utc = pd.to_datetime(ev["accepted_utc"].str[:19]).dt.tz_localize("UTC")
    ev["released_et"] = utc.dt.tz_convert("America/New_York").dt.tz_localize(None)
    ev = ev.sort_values("released_et", kind="stable")
    ev["r"] = reaction_index(ev["released_et"], close.index)
    ev = ev[ev["r"] < len(close) - 1]
    ev["reaction_day"] = close.index[ev["r"]]

    log_close = np.log(close.values)
    log_bench = np.log(close[BENCHMARK].values)
    row, col = ev["r"].values, close.columns.get_indexer(ev["ticker"])

    def excess(first: int, last: int) -> np.ndarray:
        """Excess log return over trading days R+first .. R+last."""
        a, b = row + first - 1, row + last
        ok = (a >= 0) & (b < len(close))
        out = np.full(len(ev), np.nan)
        out[ok] = (log_close[b[ok], col[ok]] - log_close[a[ok], col[ok]]) - (log_bench[b[ok]] - log_bench[a[ok]])
        return out

    ev["ret_reaction"] = excess(0, 0)
    ev["ret_before20"] = excess(-20, -1)
    for days in HORIZONS:
        ev[f"ret_after{days}"] = excess(1, days)

    # Split the reaction day at the open, only for releases made outside trading hours.
    hour = ev["released_et"].dt.hour + ev["released_et"].dt.minute / 60
    ev["outside_hours"] = (hour < 9.5) | (hour >= 16)
    intraday = np.log(close / open_.reindex_like(close))
    intraday = intraday.sub(intraday[BENCHMARK], axis=0)
    ev["ret_open_close"] = np.where(ev["outside_hours"], intraday.values[row, col], np.nan)
    ev["ret_gap"] = ev["ret_reaction"] - ev["ret_open_close"]

    ev = ev.sort_values(["ticker", "released_et"], kind="stable")
    history = ev.groupby("ticker")["tone"].transform(
        lambda s: s.shift(1).rolling(TONE_HISTORY, min_periods=TONE_HISTORY_MIN).mean())
    ev["tone_change"] = ev["tone"] - history

    ev = ev.sort_values("reaction_day", kind="stable").drop(columns="r")
    sue = standardized_surprise(eps)
    if sue.empty:
        return ev.assign(quarter_end=pd.NaT, eps_surprise=np.nan).reset_index(drop=True)
    sue["quarter_end"] = sue["quarter_end"].astype(ev["reaction_day"].dtype)
    return pd.merge_asof(ev, sue.sort_values("quarter_end", kind="stable"),
                         left_on="reaction_day", right_on="quarter_end", by="ticker",
                         direction="backward", tolerance=pd.Timedelta(days=EPS_MATCH_DAYS))
