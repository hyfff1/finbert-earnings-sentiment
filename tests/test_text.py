from earnings_tone.edgar import find_exhibit, quarterly_eps
from earnings_tone.hong_kong import classify_title
from earnings_tone.text import html_to_text, narrative_sentences

PAGE = """<html><style>p {color: red}</style><body>
<p>Example Corp. delivered record revenue in the third quarter.&nbsp;Demand was strong across all regions this year.</p>
<table><tr><td>Revenue</td><td>1,234.5</td><td>1,100.2</td><td>2,345.6</td><td>2,001.7</td></tr></table>
<p>This press release contains forward-looking statements about future results.</p>
<p>Short line.</p><p>&#8226; Operating costs rose because of higher freight and wages.</p></body></html>"""


def test_only_narrative_sentences_survive():
    assert narrative_sentences(html_to_text(PAGE)) == [
        "Example Corp. delivered record revenue in the third quarter.",
        "Demand was strong across all regions this year.",
        "Operating costs rose because of higher freight and wages.",
    ]


def test_sentence_limit():
    assert len(narrative_sentences(html_to_text(PAGE), limit=2)) == 2


def test_exhibit_99_1_is_preferred():
    row = "<tr><td>{n}</td><td>x</td><td><a href=\"{href}\">f</a></td><td>{kind}</td></tr>"
    page = "".join(row.format(n=i, href=h, kind=k) for i, (h, k) in enumerate(
        [("/a/8k.htm", "8-K"), ("/a/slides.htm", "EX-99.2"), ("/ix?doc=/a/release.htm", "EX-99.1")]))
    assert find_exhibit(page) == "/a/release.htm"
    assert find_exhibit("<html></html>") == ""


def test_quarterly_eps_keeps_first_report_of_single_quarters():
    def fact(start, end, filed, val):
        return dict(start=start, end=end, filed=filed, val=val, form="10-Q")
    facts = {"facts": {"us-gaap": {"EarningsPerShareDiluted": {"units": {"USD/shares": [
        fact("2024-01-01", "2024-03-31", "2024-05-01", 1.0),
        fact("2024-01-01", "2024-03-31", "2025-05-01", 0.9),    # restated a year later: ignored
        fact("2024-01-01", "2024-06-30", "2024-08-01", 2.2),    # six months: ignored
    ]}}}}}
    assert quarterly_eps("ABC", facts)["eps"].tolist() == [1.0]


def test_hong_kong_titles():
    assert classify_title("Positive Profit Alert") == 1
    assert classify_title("PROFIT WARNING") == -1
    assert classify_title("Positive profit alert and profit warning") == 0
    assert classify_title("Monthly return") == 0
