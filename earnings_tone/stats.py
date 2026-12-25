"""Monthly rank correlations, Fama-MacBeth regressions and t-statistics."""
import numpy as np
import pandas as pd

from .config import MIN_RELEASES_FM, MIN_RELEASES_IC


def t_stat(x: pd.Series) -> float:
    return float(x.mean() / x.std() * np.sqrt(len(x)))


def newey_west_t(x: pd.Series, lags: int = 3) -> float:
    """t-statistic that allows for correlation between neighboring months."""
    e = (x - x.mean()).values
    n = len(e)
    var = e @ e / n
    for k in range(1, lags + 1):
        var += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / n
    return float(x.mean() / np.sqrt(var / n))


def cluster_t(x: pd.Series, groups: pd.Series) -> float:
    """t-statistic of a mean when observations in the same group move together."""
    frame = pd.DataFrame({"x": x.values, "g": groups.values}).dropna()
    total = (frame["x"] - frame["x"].mean()).groupby(frame["g"]).sum()
    g = len(total)
    se = np.sqrt((total ** 2).sum() * g / (g - 1)) / len(frame)
    return float(frame["x"].mean() / se)


def month(events: pd.DataFrame) -> pd.Series:
    return events["reaction_day"].dt.to_period("M")


def monthly_ic(events: pd.DataFrame, signal: str, target: str, min_releases: int = MIN_RELEASES_IC) -> pd.Series:
    """Spearman rank correlation of signal and return across the releases of each month."""
    use = events.dropna(subset=[signal, target])
    out = {m: g[signal].rank().corr(g[target].rank())
           for m, g in use.groupby(month(use)) if len(g) >= min_releases}
    return pd.Series(out, dtype=float).sort_index()


def fama_macbeth(events: pd.DataFrame, target: str, signals: list[str]) -> pd.DataFrame:
    """Regress returns on ranked signals month by month; average the monthly coefficients."""
    use = events.dropna(subset=[target] + signals)
    betas = []
    for _, g in use.groupby(month(use)):
        if len(g) < MIN_RELEASES_FM:
            continue
        x = np.column_stack([np.ones(len(g)), g[signals].rank(pct=True) - 0.5])
        betas.append(np.linalg.lstsq(x, g[target].values, rcond=None)[0][1:])
    betas = pd.DataFrame(betas, columns=signals)
    return pd.DataFrame({"coef_bp": betas.mean() * 1e4, "t": betas.apply(t_stat), "months": len(betas)})
