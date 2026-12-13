"""Text normalisation shared by lexical retrieval and the rule checks."""
import re
import unicodedata

STOPWORDS = frozenset(
    "a an the and for are as at by from in of on or our that their this through to with is its them "
    "each be it under provide give identify show".split())
NUMBER_WORDS = {w: str(i) for i, w in enumerate("one two three four five six seven eight nine".split(), start=1)}
MONTHS = "january february march april may june july august september october november december".split()

_COMBINING_MARKS = re.compile("[̀-ͯ]")
_DASHES = re.compile("[-‐‑–—]")
_THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}\b)", re.ASCII)
_ORDINAL = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)\b", re.ASCII)
_NUMBER_WORD = re.compile(r"\b(" + "|".join(NUMBER_WORDS) + r")\b", re.ASCII)
_DAY_MONTH_YEAR = re.compile(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b", re.ASCII)
_YEAR_MONTH_DAY = re.compile(r"\b(\d{4}) (\d{2}) (\d{2})\b", re.ASCII)
_WORD = re.compile(r"[a-z0-9]+")


def normalize(text: str) -> str:
    """Lowercase, strip accents and separators, and write numbers and dates one way."""
    text = _COMBINING_MARKS.sub("", unicodedata.normalize("NFKD", text).lower())
    text = text.replace("’", "").replace("'", "")
    text = _DASHES.sub(" ", text)
    text = _THOUSANDS.sub("", text)
    text = _ORDINAL.sub(r"\1", text)
    text = _NUMBER_WORD.sub(lambda m: NUMBER_WORDS[m.group(1)], text)
    text = _DAY_MONTH_YEAR.sub(_day_month_year, text)
    text = _YEAR_MONTH_DAY.sub(_year_month_day, text)
    return " ".join(text.split())


def tokens(text: str) -> list[str]:
    """Normalised words without stopwords, with a light plural strip."""
    return [_singular(t) for t in _WORD.findall(normalize(text)) if t not in STOPWORDS]


def _singular(token: str) -> str:
    if len(token) > 4 and token.endswith("ies"):
        return token[:-3] + "y"
    if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def _month(number: str) -> str | None:
    index = int(number) - 1
    return MONTHS[index] if 0 <= index < 12 else None


def _day_month_year(m: re.Match) -> str:
    day, month, year = m.groups()
    name = _month(month)
    return f"{day} {name} {year}" if name else m.group(0)


def _year_month_day(m: re.Match) -> str:
    year, month, day = m.groups()
    name = _month(month)
    return f"{int(day)} {name} {year}" if name else m.group(0)
