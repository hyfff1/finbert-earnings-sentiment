"""Download earnings releases (8-K item 2.02, exhibit 99.1) and EPS history from SEC EDGAR."""
import json
import os
import re
import threading
import time
from pathlib import Path

import pandas as pd
import requests

from .text import html_to_text

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/"


class Edgar:
    """Small EDGAR client: declares who is asking, stays under the rate limit, caches to disk."""

    def __init__(self, cache: Path, requests_per_second: float = 6.0):
        agent = os.environ.get("SEC_USER_AGENT", "").strip()
        if not agent:
            raise SystemExit(
                "Set SEC_USER_AGENT to your name and email first. The SEC asks every script to say "
                "who runs it: https://www.sec.gov/os/accessing-edgar-data"
            )
        self.session = requests.Session()
        self.session.headers["User-Agent"] = agent
        self.cache = Path(cache)
        self.gap = 1.0 / requests_per_second   # the SEC allows at most 10 requests a second
        self._lock, self._last = threading.Lock(), 0.0

    def get(self, url: str) -> str | None:
        """Text of `url`; None if the document does not exist."""
        for attempt in range(4):
            with self._lock:
                time.sleep(max(0.0, self._last + self.gap - time.time()))
                self._last = time.time()
            try:
                reply = self.session.get(url, timeout=60)
            except requests.RequestException:
                time.sleep(3)
                continue
            if reply.status_code == 200:
                return reply.text
            if reply.status_code == 403:
                raise RuntimeError("SEC refused the request. Check SEC_USER_AGENT, then try later.")
            if reply.status_code in (429, 503):
                wait = reply.headers.get("Retry-After", "")
                time.sleep(float(wait) if wait.isdigit() else 10 * (attempt + 1))
                continue
            return None
        raise RuntimeError(f"No answer from the SEC after 4 tries: {url}")

    def cached(self, name: str, url: str) -> str | None:
        path = self.cache / name
        if not path.exists():
            body = self.get(url)
            if body is None:
                return None
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
        return path.read_text(encoding="utf-8")

    def ciks(self) -> dict[str, int]:
        table = json.loads(self.cached("company_tickers.json", TICKERS_URL))
        return {row["ticker"]: row["cik_str"] for row in table.values()}

    def earnings_filings(self, ticker: str, cik: int, since: str) -> pd.DataFrame:
        """All 8-K filings with item 2.02 ("Results of Operations") filed on or after `since`."""
        name = f"CIK{cik:010d}.json"
        first = self.cached(f"submissions/{name}", SUBMISSIONS_URL + name)
        if first is None:
            return pd.DataFrame()
        filings = json.loads(first)["filings"]
        blocks = [filings["recent"]]
        for older in filings.get("files", []):
            if older.get("filingTo", "9999") >= since:
                body = self.cached(f"submissions/{older['name']}", SUBMISSIONS_URL + older["name"])
                if body:
                    blocks.append(json.loads(body))
        rows = [
            dict(ticker=ticker, cik=cik, accession=b["accessionNumber"][i], filed=b["filingDate"][i],
                 accepted_utc=b["acceptanceDateTime"][i])
            for b in blocks for i, form in enumerate(b["form"])
            if form == "8-K" and "2.02" in str(b["items"][i]) and b["filingDate"][i] >= since
        ]
        return pd.DataFrame(rows)

    def release_text(self, cik: int, accession: str) -> str:
        """Plain text of exhibit 99.1, or of the first other exhibit 99; empty if there is none."""
        path = self.cache / "releases" / f"{accession}.txt"
        if path.exists():
            return path.read_text(encoding="utf-8")
        base = ARCHIVE_URL.format(cik=cik, folder=accession.replace("-", ""))
        index = self.get(f"{base}{accession}-index.htm")
        link = find_exhibit(index or "")
        page = self.get("https://www.sec.gov" + link if link.startswith("/") else link) if link else ""
        text = html_to_text(page or "")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return text

    def company_facts(self, cik: int) -> dict:
        body = self.cached(f"facts/{cik}.json", FACTS_URL.format(cik=cik))
        return json.loads(body) if body else {}


def find_exhibit(index_page: str) -> str:
    """Link to exhibit 99.1 in a filing's index page (falls back to the first EX-99.x)."""
    links = []
    for row in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", index_page):
        cells = re.findall(r"(?is)<td[^>]*>(.*?)</td>", row)
        if len(cells) >= 4 and cells[3].strip().upper().startswith("EX-99"):
            href = re.search(r'href="([^"]+)"', cells[2])
            if href:
                links.append((href.group(1).replace("/ix?doc=", ""), cells[3].strip()))
    links.sort(key=lambda link: (link[1] != "EX-99.1", link[1]))
    return links[0][0] if links else ""


def quarterly_eps(ticker: str, facts: dict) -> pd.DataFrame:
    """Quarterly EPS as first reported, from the XBRL company facts."""
    gaap = facts.get("facts", {}).get("us-gaap", {})
    rows = []
    for tag in ("EarningsPerShareDiluted", "EarningsPerShareBasic"):
        rows += gaap.get(tag, {}).get("units", {}).get("USD/shares", [])
    rows = [r for r in rows if "start" in r]
    if not rows:
        return pd.DataFrame(columns=["ticker", "quarter_end", "eps"])
    eps = pd.DataFrame(rows)
    for col in ("start", "end", "filed"):
        eps[col] = pd.to_datetime(eps[col])
    one_quarter = (eps["end"] - eps["start"]).dt.days.between(80, 100)
    eps = eps[one_quarter].sort_values("filed", kind="stable").drop_duplicates("end", keep="first")
    return pd.DataFrame({"ticker": ticker, "quarter_end": eps["end"], "eps": eps["val"]}).reset_index(drop=True)
