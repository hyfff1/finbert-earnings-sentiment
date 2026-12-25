"""The whole path from filing to event row, with the internet and the model replaced by stand-ins."""
import json

import numpy as np
import pandas as pd
import pytest

from earnings_tone import pipeline
from earnings_tone.edgar import Edgar

GOOD = "Revenue grew strongly and margins improved in every region of the business."
BAD = "Revenue fell sharply and margins declined in every region of the business."


def fake_web(url):
    if url.endswith("company_tickers.json"):
        return json.dumps({"0": {"ticker": "ABC", "cik_str": 1}, "1": {"ticker": "XYZ", "cik_str": 2}})
    if "/submissions/" in url:
        cik = int(url[-15:-5])
        dates = ["2025-02-03", "2025-05-05", "2025-08-04", "2025-11-03"]
        return json.dumps({"filings": {"files": [], "recent": {
            "form": ["8-K"] * 4 + ["10-Q"], "items": ["2.02,9.01"] * 4 + [""],
            "accessionNumber": [f"{cik:010d}-25-{i:06d}" for i in range(5)],
            "filingDate": dates + ["2025-11-04"],
            "acceptanceDateTime": [f"{d}T21:05:00.000Z" for d in dates] + ["2025-11-04T21:00:00.000Z"]}}})
    if url.endswith("-index.htm"):
        return f'<tr><td>1</td><td>r</td><td><a href="{url[len("https://www.sec.gov"):-10]}.htm">r</a></td><td>EX-99.1</td></tr>'
    if "/Archives/" in url:
        return "".join(f"<p>{(GOOD if '-000003' in url else BAD)}</p>" for _ in range(6))
    return None    # no company facts


class FakeModel:
    def __call__(self, sentences):
        return np.array([[0.9, 0.05] if s == GOOD else [0.05, 0.9] for s in sentences])


def fake_prices(tickers, start):
    days = pd.bdate_range(start, "2026-03-31")
    walk = np.random.default_rng(0).normal(0, 0.01, (len(days), len(tickers) + 1)).cumsum(axis=0)
    close = pd.DataFrame(100 * np.exp(walk), index=days, columns=tickers + ["SPY"])
    return close, close.shift(1).bfill()


def test_pipeline_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setenv("SEC_USER_AGENT", "test")
    monkeypatch.setattr(Edgar, "get", lambda self, url: fake_web(url))
    monkeypatch.setattr(pipeline, "FinBert", FakeModel)
    monkeypatch.setattr(pipeline, "download_prices", fake_prices)
    events = pipeline.run(["ABC", "XYZ", "GONE"], "2025-01-01", tmp_path)
    assert len(events) == 8                                    # the 10-Q and the unknown ticker are left out
    last = events[events["accession"].str.endswith("000003")]
    assert last["tone"].tolist() == pytest.approx([0.85, 0.85])
    assert last["tone_change"].tolist() == pytest.approx([1.70, 1.70])
    assert events["outside_hours"].all()
    assert events["ret_gap"].notna().all()
    assert (tmp_path / "events.csv").exists()
    assert "nothing to compare" in pipeline.compare_with_study(events)


def test_sec_contact_is_required(tmp_path, monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    with pytest.raises(SystemExit):
        Edgar(cache=tmp_path)
