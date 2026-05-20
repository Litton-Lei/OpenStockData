"""Utility helpers shared by data-source modules."""

from __future__ import annotations

import re
from html import unescape
from datetime import date, datetime
from typing import Any, Iterable, Mapping, Optional

_CODE_RE = re.compile(r"(?P<code>\d{6})")
_HTML_RE = re.compile(r"<[^>]+>")


def normalize_code(code: str | int) -> str:
    """Return a six-digit stock code from common inputs such as ``sh600519``."""
    text = str(code).strip().lower()
    match = _CODE_RE.search(text)
    if not match:
        raise ValueError(f"invalid A-share code: {code!r}")
    return match.group("code")


def detect_market(code: str | int) -> str:
    """Return ``sh``, ``sz`` or ``bj`` for a six-digit A-share code."""
    text = str(code).strip().lower()
    if text.startswith(("sh", "sz", "bj")):
        return text[:2]
    if text.endswith((".sh", ".sz", ".bj")):
        return text[-2:]
    normalized = normalize_code(code)
    if normalized.startswith(("5", "6", "9")):
        return "sh"
    if normalized.startswith(("4", "8")):
        return "bj"
    if normalized.startswith(("0", "1", "2", "3")):
        return "sz"
    raise ValueError(f"cannot detect market for code: {code!r}")


def get_market_prefix(code: str | int) -> str:
    """Alias for ``detect_market`` kept for compatibility with the source skill."""
    return detect_market(code)


def eastmoney_sec_code(code: str | int) -> str:
    """Return EastMoney secid notation, for example ``1.600519``."""
    normalized = normalize_code(code)
    market_id = "1" if detect_market(normalized) == "sh" else "0"
    return f"{market_id}.{normalized}"


def tencent_symbol(code: str | int) -> str:
    """Return Tencent symbol notation, for example ``sh600519``."""
    text = str(code).strip().lower()
    if re.match(r"^(sh|sz|bj)\d{6}$", text):
        return text
    normalized = normalize_code(code)
    return f"{detect_market(normalized)}{normalized}"


def tencent_index_symbol(code: str | int) -> str:
    """Return Tencent index notation for common mainland indexes."""
    text = str(code).strip().lower()
    if re.match(r"^(sh|sz|bj)\d{6}$", text):
        return text
    normalized = normalize_code(code)
    if normalized.startswith("399"):
        return f"sz{normalized}"
    return f"sh{normalized}"


def fmt_date(value: str | date | datetime | None, default: str | None = None) -> str | None:
    """Format date-like values as ``YYYY-MM-DD`` strings."""
    if value is None:
        return default
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def get_nested(data: Mapping[str, Any], path: Iterable[str], default: Any = None) -> Any:
    """Read a nested mapping value without raising ``KeyError``."""
    current: Any = data
    for key in path:
        if not isinstance(current, Mapping):
            return default
        current = current.get(key)
        if current is None:
            return default
    return current


def to_float(value: Any) -> Optional[float]:
    """Convert upstream numeric-ish values, returning ``None`` for blanks."""
    if value in (None, "", "-", "--"):
        return None
    try:
        return float(str(value).replace(",", "").replace("%", ""))
    except (TypeError, ValueError):
        return None


def safe_float(value: Any, default: float = 0.0) -> float:
    """Convert upstream values to float with a numeric default."""
    converted = to_float(value)
    return default if converted is None else converted


def jsonp_to_json(text: str) -> Any:
    """Parse JSONP text into Python objects."""
    import json

    start = text.find("(")
    end = text.rfind(")")
    if start < 0 or end <= start:
        return json.loads(text)
    return json.loads(text[start + 1 : end])


def clean_html(text: Any) -> str:
    """Remove HTML tags from upstream snippets."""
    if text is None:
        return ""
    return unescape(_HTML_RE.sub("", str(text))).strip()
