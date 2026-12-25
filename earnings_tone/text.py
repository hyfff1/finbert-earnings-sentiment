"""Turn the HTML of a press release into the narrative sentences FinBERT should read."""
import html
import re

from .config import MAX_SENTENCES

_BOILERPLATE = re.compile(
    r"(?i)forward-looking|safe harbor|non-gaap financial measure|conference call|webcast|"
    r"about [A-Z]|investor relations|press release|www\.|http"
)


def html_to_text(page: str) -> str:
    """Strip tags but keep line breaks, so table rows stay on lines of their own."""
    page = re.sub(r"(?is)<(script|style).*?</\1>", " ", page)
    page = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>", "\n", page)
    page = html.unescape(re.sub(r"(?s)<[^>]+>", " ", page))
    page = re.sub(r"[ \t\xa0]+", " ", page)
    return re.sub(r"\n\s*\n+", "\n", page).strip()


def narrative_sentences(text: str, limit: int = MAX_SENTENCES) -> list[str]:
    """First `limit` sentences, without table rows (many digits) and legal boilerplate."""
    kept = []
    for line in re.split(r"\n|•|◦|·|▪", text):
        line = re.sub(r"\s+", " ", line).strip()
        for sentence in re.split(r'(?<=[.!?])\s+(?=[A-Z"“])', line):
            sentence = sentence.strip()
            if not 30 <= len(sentence) <= 600:
                continue
            if sum(c.isdigit() for c in sentence) / len(sentence) > 0.15:
                continue
            if _BOILERPLATE.search(sentence):
                continue
            kept.append(sentence)
            if len(kept) == limit:
                return kept
    return kept
