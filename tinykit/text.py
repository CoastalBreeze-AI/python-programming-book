"""Cleaning, tokenizing, and classifying text (Chapter 7).

Every function takes and returns ordinary strings, lists, and sets, so the
module works on any text. The lab applies it to the company's support
tickets and catalog titles.
"""
import re
import unicodedata

# Letters that Unicode treats as letters in their own right, not
# as a base
# letter plus a mark, so NFKD can't take them apart.
FOLD = {"ø": "o", "æ": "ae", "œ": "oe", "đ": "d", "ł": "l", "þ": "th"}

WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)*")
CODE = re.compile(r"\b[Ee](\d{3})\b")
TRAILING = "?!.,;: "

TICKET_RULES = [
    ("cancellation", {"cancel"}),
    ("billing", {"bill", "charged", "refund", "invoice", "declined"}),
    ("technical", {"buffering", "crashes", "sound", "error", "log"}),
    ("account", {"email", "password", "profile", "payment", "switch"}),
]


def normalize(text: str) -> str:
    """Return a canonical form of text for comparison and matching.

    Applies NFKC, case folding, and whitespace collapsing, and strips
    trailing punctuation. The result is for matching, not for display.
    """
    text = unicodedata.normalize("NFKC", text).casefold()
    text = " ".join(text.split())
    return text.rstrip(TRAILING)


def tokenize(text: str) -> list[str]:
    """Split normalized text into word tokens: runs of letters and digits,
    with internal apostrophes kept, so "can't" is one token."""
    return WORD.findall(normalize(text))


def extract_codes(text: str) -> list[str]:
    """Return the error codes (E followed by three digits) in text, in
    order, in upper case, whatever case the text used."""
    return ["E" + digits for digits in CODE.findall(text)]


def classify(text: str, rules: list[tuple[str, set[str]]],
             default: str = "unknown") -> str:
    """Return the category of the first rule whose keywords share a token
    with text, or default if no rule matches. Rule order matters."""
    tokens = set(tokenize(text))
    for category, keywords in rules:
        if tokens & keywords:
            return category
    return default


def jaccard(a: str, b: str) -> float:
    """Return the Jaccard similarity of the token sets of a and b: the size
    of their intersection divided by the size of their union."""
    sa, sb = set(tokenize(a)), set(tokenize(b))
    if not sa and not sb:
        return 1.0
    return len(sa & sb) / len(sa | sb)


def strip_accents(text: str) -> str:
    """Remove accents and other combining marks, and fold the letters in
    FOLD, so "Østergaard" becomes "Ostergaard". Case is kept."""
    decomposed = unicodedata.normalize("NFKD", text)
    bare = "".join([ch for ch in decomposed if not unicodedata.combining(ch)])
    out = []
    for ch in bare:
        folded = FOLD.get(ch.lower(), ch)
        out.append(folded.upper() if ch.isupper() and folded != ch else folded)
    return "".join(out)


def slugify(title: str) -> str:
    """Return an ASCII slug for a URL: "The Paper Café" -> "the-paper-cafe".

    Raises ValueError if nothing is left, since an empty slug can't name a page.
    """
    folded = strip_accents(title).casefold().replace("'", "")
    slug = re.sub(r"[^a-z0-9]+", "-", folded).strip("-")
    if not slug:
        raise ValueError(f"cannot make a slug from {title!r}")
    return slug


def name_key(name: str) -> str:
    """Return a key for matching person names that ignores case, accents,
    apostrophes, extra spaces, and Unicode spelling differences."""
    folded = strip_accents(normalize(name)).replace("'", "").replace("\u2019", "")
    return " ".join(re.findall(r"[a-z0-9]+", folded))
