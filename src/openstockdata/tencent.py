"""Tencent quote endpoints."""

from __future__ import annotations

from typing import Any, Iterable

from .http import HttpClient, dataframe
from .utils import normalize_code, safe_float, tencent_index_symbol, tencent_symbol


def _parse_tencent_line(line: str) -> dict[str, Any]:
    _, payload = line.split("=", 1)
    values = payload.strip().strip('";').split("~")
    return {
        "name": values[1] if len(values) > 1 else None,
        "code": values[2] if len(values) > 2 else None,
        "price": safe_float(values[3]) if len(values) > 3 else 0,
        "last_close": safe_float(values[4]) if len(values) > 4 else 0,
        "pre_close": safe_float(values[4]) if len(values) > 4 else 0,
        "open": safe_float(values[5]) if len(values) > 5 else 0,
        "volume": values[6] if len(values) > 6 else None,
        "bid": values[9] if len(values) > 9 else None,
        "ask": values[19] if len(values) > 19 else None,
        "time": values[30] if len(values) > 30 else None,
        "change": safe_float(values[31]) if len(values) > 31 else 0,
        "change_percent": safe_float(values[32]) if len(values) > 32 else 0,
        "change_pct": safe_float(values[32]) if len(values) > 32 else 0,
        "high": safe_float(values[33]) if len(values) > 33 else 0,
        "low": safe_float(values[34]) if len(values) > 34 else 0,
        "amount_wan": safe_float(values[37]) if len(values) > 37 else 0,
        "turnover_rate": safe_float(values[38]) if len(values) > 38 else 0,
        "turnover_pct": safe_float(values[38]) if len(values) > 38 else 0,
        "pe": safe_float(values[39]) if len(values) > 39 else 0,
        "pe_ttm": safe_float(values[39]) if len(values) > 39 else 0,
        "amplitude_pct": safe_float(values[43]) if len(values) > 43 else 0,
        "mcap_yi": safe_float(values[44]) if len(values) > 44 else 0,
        "float_mcap_yi": safe_float(values[45]) if len(values) > 45 else 0,
        "market_cap": safe_float(values[44]) if len(values) > 44 else 0,
        "pb": safe_float(values[46]) if len(values) > 46 else 0,
        "limit_up": safe_float(values[47]) if len(values) > 47 else 0,
        "limit_down": safe_float(values[48]) if len(values) > 48 else 0,
        "vol_ratio": safe_float(values[49]) if len(values) > 49 else 0,
        "pe_static": safe_float(values[52]) if len(values) > 52 else 0,
        "raw": values,
    }


def realtime_quotes(
    codes: Iterable[str | int],
    *,
    asset_type: str = "stock",
    client: HttpClient | None = None,
) -> dict[str, dict[str, Any]]:
    """Fetch batch real-time quotes from Tencent.

    ``asset_type="index"`` switches ambiguous codes such as ``000001`` to
    index notation (``sh000001``) instead of stock notation (``sz000001``).
    """
    http = client or HttpClient(headers={"Referer": "https://gu.qq.com/"})
    symbols = [
        tencent_index_symbol(code) if asset_type == "index" else tencent_symbol(code)
        for code in codes
    ]
    text = http.get("https://qt.gtimg.cn/q=" + ",".join(symbols)).content.decode(
        "gbk", errors="ignore"
    )
    result: dict[str, dict[str, Any]] = {}
    for line in text.strip().split(";"):
        if not line.strip() or "=" not in line or '"' not in line:
            continue
        symbol = line.split("=")[0].split("_")[-1]
        code = symbol[2:]
        row = _parse_tencent_line(line)
        row["symbol"] = symbol
        row["code"] = code
        result[code] = row
    return result


def realtime_quote(code: str | int, *, client: HttpClient | None = None) -> dict[str, Any]:
    """Fetch real-time quote data from Tencent."""
    return realtime_quotes([code], client=client).get(normalize_code(code), {"code": normalize_code(code)})


def index_quote(code: str | int, *, client: HttpClient | None = None) -> dict[str, Any]:
    """Fetch a Tencent index quote, for example ``000001`` for 上证指数."""
    return realtime_quotes([code], asset_type="index", client=client).get(
        normalize_code(code), {"code": normalize_code(code)}
    )


def minute_bars(
    code: str | int,
    *,
    scale: int = 1,
    data_len: int = 240,
    client: HttpClient | None = None,
):
    """Fetch intraday minute bars from Tencent."""
    http = client or HttpClient(headers={"Referer": "https://gu.qq.com/"})
    params = {
        "param": f"{tencent_symbol(code)},m{scale},,{data_len}",
        "r": "0.1",
    }
    payload = http.json("https://ifzq.gtimg.cn/appstock/app/kline/mkline", params=params)
    data = payload.get("data", {})
    symbol_data = data.get(tencent_symbol(code), {})
    m_key = f"m{scale}"
    lines = symbol_data.get(m_key) or []
    fields = ["datetime", "open", "close", "high", "low", "volume"]
    return dataframe([dict(zip(fields, item)) for item in lines])
