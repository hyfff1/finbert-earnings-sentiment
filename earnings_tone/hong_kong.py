"""Side study without FinBERT: profit alerts and profit warnings of Hong Kong stocks.

Announcements are classified by their HKEX title only.
"""
import numpy as np
import pandas as pd

from .stats import cluster_t, month, t_stat

POSITIVE = ("POSITIVE PROFIT", "PROFIT ALERT", "INCREASE IN PROFIT", "PROFIT INCREASE", "TURNAROUND", "EXPECTED INCREASE")
NEGATIVE = ("PROFIT WARNING", "DECREASE IN PROFIT", "LOSS")


def classify_title(title: str) -> int:
    """+1 for a positive profit alert, -1 for a profit warning, 0 if the title does not say."""
    title = title.upper()
    if any(k in title for k in POSITIVE) and "WARNING" not in title:
        return 1
    if any(k in title for k in NEGATIVE) and "POSITIVE" not in title:
        return -1
    return 0


def summary(events: pd.DataFrame) -> pd.DataFrame:
    """Mean 60-day return against stocks of similar turnover (within 5 percentile points)."""
    rows = []
    liquid = events["turnover_percentile"] >= 0.7
    for name, use in (("profit warning, all", events[events["direction"] == -1]),
                      ("profit warning, top 30% by turnover", events[(events["direction"] == -1) & liquid]),
                      ("positive alert, all", events[events["direction"] == 1])):
        x = use["ret_after60_matched"].dropna()
        rows.append(dict(event=name, announcements=len(use), with_60_days=len(x), mean_pct=x.mean() * 100, t=t_stat(x),
                         t_month_clustered=cluster_t(x, month(use).loc[x.index]),
                         years_negative=int((x.groupby(use["reaction_day"].dt.year).mean() < 0).sum()),
                         years=use["reaction_day"].dt.year.nunique()))
    return pd.DataFrame(rows)
