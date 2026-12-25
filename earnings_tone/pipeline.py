"""The full path from SEC filings to event returns, for a few tickers or for the whole universe."""
from pathlib import Path

import pandas as pd

from .config import BENCHMARK, DATA
from .edgar import Edgar, quarterly_eps
from .events import build_events
from .finbert import FinBert, tone_of_release
from .text import narrative_sentences


def download_prices(tickers: list[str], start: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Daily close and open from Yahoo Finance, adjusted for splits and dividends."""
    import yfinance as yf

    prices = yf.download(tickers + [BENCHMARK], start=start, auto_adjust=True, progress=False)
    return prices["Close"].dropna(how="all"), prices["Open"].dropna(how="all")


def run(tickers: list[str] | None, since: str, out: Path) -> pd.DataFrame:
    out.mkdir(parents=True, exist_ok=True)
    tickers = tickers or pd.read_csv(DATA / "universe.csv", keep_default_na=False)["ticker"].tolist()
    sec = Edgar(cache=out / "sec")
    ciks = sec.ciks()
    unknown = [t for t in tickers if t not in ciks]
    if unknown:
        print("not in the SEC ticker list today, skipped:", ", ".join(unknown))
    tickers = [t for t in tickers if t in ciks]

    filings = pd.concat([sec.earnings_filings(t, ciks[t], since) for t in tickers], ignore_index=True)
    filings = filings.drop_duplicates("accession")
    print(f"{len(filings)} earnings filings from {len(tickers)} companies")

    model, rows = FinBert(), []
    for i, filing in enumerate(filings.itertuples(), 1):
        sentences = narrative_sentences(sec.release_text(filing.cik, filing.accession))
        if sentences:
            rows.append(dict(ticker=filing.ticker, accession=filing.accession, accepted_utc=filing.accepted_utc,
                             **tone_of_release(model(sentences))))
        if i % 25 == 0:
            print(f"scored {i} of {len(filings)}")
    scores = pd.DataFrame(rows)
    scores.to_csv(out / "scores.csv", index=False)

    eps = pd.concat([quarterly_eps(t, sec.company_facts(ciks[t])) for t in tickers], ignore_index=True)
    first_price = (pd.Timestamp(since) - pd.Timedelta(days=60)).strftime("%Y-%m-%d")
    close, open_ = download_prices(tickers, first_price)
    events = build_events(scores, close, open_, eps)
    events.to_csv(out / "events.csv", index=False)
    return events


def compare_with_study(events: pd.DataFrame) -> str:
    """Do freshly computed scores and gaps agree with the ones shipped in data/?"""
    study = pd.read_csv(DATA / "us_events.csv.gz")
    both = events.merge(study, on="accession", suffixes=("", "_study"))
    if len(both) < 3:
        return "fewer than 3 releases in common with the study, nothing to compare"
    return (f"{len(both)} releases in common with the study: "
            f"largest tone difference {(both['tone'] - both['tone_study']).abs().max():.4f}, "
            f"largest gap difference {(both['ret_gap'] - both['ret_gap_study']).abs().max() * 1e4:.1f} bp")
