"""Recompute every table that the shipped event files allow. No download, a few seconds."""
import pandas as pd

from .after_hours import holdout_table
from .config import DATA, RESULTS
from .hong_kong import summary
from .portfolios import intraday_long_short
from .stats import fama_macbeth, monthly_ic, newey_west_t, t_stat

SIGNALS = ("tone", "tone_change", "eps_surprise")
WINDOWS = ("ret_reaction", "ret_gap", "ret_open_close", "ret_after5", "ret_after20", "ret_after60")


def load(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA / f"{name}.csv.gz", parse_dates=["reaction_day"], dtype={"code": str})


def ic_table(events: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for signal in SIGNALS:
        for window in WINDOWS:
            ic = monthly_ic(events, signal, window)
            rows.append(dict(signal=signal, window=window, months=len(ic), mean_ic=ic.mean(), t=t_stat(ic),
                             t_newey_west=newey_west_t(ic), share_of_months_positive=(ic > 0).mean()))
    return pd.DataFrame(rows)


def fama_macbeth_table(events: pd.DataFrame) -> pd.DataFrame:
    parts = []
    for signal in ("tone", "tone_change"):
        for target in ("ret_after20", "ret_after60"):
            fit = fama_macbeth(events, target, [signal, "eps_surprise", "ret_reaction"])
            parts.append(fit.rename_axis("variable").reset_index().assign(model=signal, target=target))
    return pd.concat(parts)[["model", "target", "variable", "coef_bp", "t", "months"]]


def tercile_table(events: pd.DataFrame) -> pd.DataFrame:
    """Average return in basis points of the bottom, middle and top third of each month's releases."""
    rows = []
    for signal in ("tone", "tone_change"):
        use = events.dropna(subset=[signal, "ret_gap"])
        rank = use.groupby(use["reaction_day"].dt.to_period("M"))[signal].rank(pct=True)
        third = pd.cut(rank, [0, 1 / 3, 2 / 3, 1], labels=["bottom", "middle", "top"])
        means = use.groupby(third, observed=True)[["ret_gap", "ret_open_close", "ret_after20"]].mean() * 1e4
        rows.append(means.rename_axis("third").reset_index().assign(signal=signal))
    return pd.concat(rows)[["signal", "third", "ret_gap", "ret_open_close", "ret_after20"]]


def robustness_table(events: pd.DataFrame) -> pd.DataFrame:
    """The gap and the 20-day result again, leaving out releases that could cause trouble."""
    lag = (events["reaction_day"] - pd.to_datetime(events["quarter_end"])).dt.days
    samples = {
        "all releases": events,
        "one release per firm and day": events.drop_duplicates(["ticker", "reaction_day"], keep=False),
        "quarter ended at least 14 days before": events[lag >= 14],
        "2018 to 2021": events[events["reaction_day"] < "2022"],
        "2022 to 2026": events[events["reaction_day"] >= "2022"],
    }
    rows = []
    for name, use in samples.items():
        for signal in SIGNALS:
            for window in ("ret_gap", "ret_after20"):
                ic = monthly_ic(use, signal, window)
                rows.append(dict(sample=name, signal=signal, window=window, months=len(ic), mean_ic=ic.mean(), t=t_stat(ic)))
    return pd.DataFrame(rows)


def run() -> dict[str, pd.DataFrame]:
    us, holdout, hk = load("us_events"), load("after_hours_holdout"), load("hk_events")
    tables = {
        "us_information_coefficients": ic_table(us),
        "us_fama_macbeth": fama_macbeth_table(us),
        "us_terciles": tercile_table(us),
        "us_intraday_long_short": pd.concat([intraday_long_short(us, s) for s in SIGNALS]),
        "us_robustness": robustness_table(us),
        "after_hours_holdout": holdout_table(holdout),
        "hk_profit_warnings": summary(hk),
    }
    RESULTS.mkdir(exist_ok=True)
    for name, table in tables.items():
        table.round(4).to_csv(RESULTS / f"{name}.csv", index=False)
    return tables
