"""Strict parsing for identifiers that arrive in query strings and form posts."""
import re

# ASCII digits only: str.isdigit() also accepts characters such as "²" or "٣" that
# int() either rejects (ValueError -> HTTP 500) or silently reinterprets. Eighteen
# digits stays inside a signed 64-bit primary key on every supported database.
_ID_RE = re.compile(r"[0-9]{1,18}")


def parse_id(raw) -> int | None:
    """Return a positive integer primary key from untrusted input, or None."""
    if not isinstance(raw, str):
        return None
    raw = raw.strip()
    if not _ID_RE.fullmatch(raw):
        return None
    value = int(raw)
    return value or None
