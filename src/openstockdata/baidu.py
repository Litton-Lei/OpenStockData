"""Baidu finance endpoints."""

from __future__ import annotations

from .http import HttpClient, dataframe
from .utils import normalize_code, safe_float, tencent_symbol

BAIDU_HEADERS = {
    "Accept": "application/vnd.finance-web.v1+json",
    "Origin": "https://gushitong.baidu.com",
    "Referer": "https://gushitong.baidu.com/",
}


def baidu_hotrank(*, market: str = "ab", client: HttpClient | None = None):
    """Fetch Baidu Finance hot-rank stocks."""
    http = client or HttpClient(headers={"Referer": "https://gushitong.baidu.com/"})
    payload = http.json(
        "https://finance.pae.baidu.com/vapi/v1/hotrank",
        params={"tn": "wisexmlnew", "dsp": "iphone", "market": market},
    )
    if isinstance(payload, list):
        return dataframe(payload)
    result = payload.get("Result")
    if isinstance(result, dict):
        body = result.get("body") or {}
        if isinstance(body, dict):
            rows = body.get("list") or result.get("list") or []
        elif isinstance(body, list):
            rows = body
        else:
            rows = result.get("list") or []
    elif isinstance(result, list):
        rows = result
    else:
        rows = []
    return dataframe(rows)


def baidu_kline_with_ma(
    code: str | int,
    *,
    start_time: str = "",
    ktype: str = "1",
    client: HttpClient | None = None,
):
    """Fetch Baidu Stock k-line rows with MA fields such as MA5/MA10/MA20."""
    http = client or HttpClient(headers=BAIDU_HEADERS)
    payload = http.json(
        "https://finance.pae.baidu.com/selfselect/getstockquotation",
        params={
            "all": "1",
            "isIndex": "false",
            "isBk": "false",
            "isBlock": "false",
            "isFutures": "false",
            "isStock": "true",
            "newFormat": "1",
            "group": "quotation_kline_ab",
            "finClientType": "pc",
            "code": normalize_code(code),
            "start_time": start_time,
            "ktype": ktype,
        },
    )
    result = payload.get("Result") if isinstance(payload, dict) else {}
    market_data = result.get("newMarketData", {}) if isinstance(result, dict) else {}
    keys = market_data.get("keys", [])
    rows = []
    raw_rows = market_data.get("marketData", "")
    for line in raw_rows.split(";"):
        if not line:
            continue
        rows.append(dict(zip(keys, line.split(","))))
    if rows:
        return dataframe(rows)

    return _tencent_kline_with_ma(code, limit=120, client=client)


def _tencent_kline_with_ma(
    code: str | int,
    *,
    limit: int = 120,
    client: HttpClient | None = None,
):
    """Fallback daily kline with locally computed MA fields."""
    http = client or HttpClient(headers={"Referer": "https://gu.qq.com/"})
    symbol = tencent_symbol(code)
    payload = http.json(
        "https://web.ifzq.gtimg.cn/appstock/app/kline/kline",
        params={"param": f"{symbol},day,,,{limit}"},
    )
    items = payload.get("data", {}).get(symbol, {}).get("day") or []
    rows = [
        {
            "time": item[0],
            "open": safe_float(item[1]),
            "close": safe_float(item[2]),
            "high": safe_float(item[3]),
            "low": safe_float(item[4]),
            "volume": safe_float(item[5]),
            "source": "tencent_fallback",
        }
        for item in items
        if len(item) >= 6
    ]
    frame = dataframe(rows)
    if frame.empty:
        return frame
    frame["ma5avgprice"] = frame["close"].rolling(5).mean()
    frame["ma10avgprice"] = frame["close"].rolling(10).mean()
    frame["ma20avgprice"] = frame["close"].rolling(20).mean()
    return frame


def baidu_concept_blocks(code: str | int, *, client: HttpClient | None = None) -> dict:
    """Fetch Baidu concept/industry/region block membership for a stock."""
    http = client or HttpClient(headers=BAIDU_HEADERS)
    payload = http.json(
        "https://finance.pae.baidu.com/api/getrelatedblock",
        params={
            "code": normalize_code(code),
            "market": "ab",
            "typeCode": "all",
            "finClientType": "pc",
        },
    )
    if str(payload.get("ResultCode", -1)) != "0":
        return {"industry": [], "concept": [], "region": [], "concept_tags": [], "raw": payload}

    result = {"industry": [], "concept": [], "region": [], "concept_tags": []}
    for block in payload.get("Result", []):
        block_type = block.get("type", "")
        for item in block.get("list", []):
            entry = {
                "name": item.get("name", ""),
                "change_pct": item.get("increase", ""),
                "desc": item.get("desc", ""),
                "raw": item,
            }
            if "行业" in block_type:
                result["industry"].append(entry)
            elif "概念" in block_type:
                result["concept"].append(entry)
                result["concept_tags"].append(entry["name"])
            elif "地域" in block_type:
                result["region"].append(entry)
    return result


def baidu_fund_flow_realtime(
    code: str | int,
    date: str,
    *,
    client: HttpClient | None = None,
):
    """Fetch Baidu minute-level fund-flow rows for one compact date ``YYYYMMDD``."""
    http = client or HttpClient(headers=BAIDU_HEADERS)
    payload = http.json(
        "https://finance.pae.baidu.com/vapi/v1/fundflow",
        params={
            "code": normalize_code(code),
            "market": "ab",
            "date": date.replace("-", ""),
            "finClientType": "pc",
        },
    )
    if str(payload.get("ResultCode", -1)) != "0":
        return dataframe([])

    rows = []
    raw = payload.get("Result", {}).get("update_data", "")
    for segment in raw.split(";"):
        parts = segment.split(",")
        if len(parts) >= 9:
            rows.append(
                {
                    "time": parts[0],
                    "main_force": parts[2],
                    "retail": parts[3],
                    "super": parts[4],
                    "large": parts[5],
                    "price": parts[8],
                }
            )
    return dataframe(rows)


def baidu_fund_flow_history(
    code: str | int,
    *,
    days: int = 20,
    client: HttpClient | None = None,
):
    """Fetch Baidu daily fund-flow rows for recent trading days."""
    http = client or HttpClient(headers=BAIDU_HEADERS)
    payload = http.json(
        "https://finance.pae.baidu.com/vapi/v1/fundsortlist",
        params={
            "code": normalize_code(code),
            "market": "ab",
            "pn": "0",
            "rn": days,
            "finClientType": "pc",
        },
    )
    if str(payload.get("ResultCode", -1)) != "0":
        return dataframe([])

    result = payload.get("Result") or {}
    rows = [
        {
            "date": item.get("showtime", ""),
            "close": item.get("closepx", ""),
            "change_pct": item.get("ratio", ""),
            "super_net_in": item.get("superNetIn", ""),
            "large_net_in": item.get("largeNetIn", ""),
            "medium_net_in": item.get("mediumNetIn", ""),
            "little_net_in": item.get("littleNetIn", ""),
            "main_in": item.get("extMainIn", ""),
            "raw": item,
        }
        for item in result.get("list", [])
    ]
    return dataframe(rows)


def baidu_report_search(
    code: str | int,
    *,
    rn: int = 20,
    pn: int = 0,
    client: HttpClient | None = None,
):
    """Search Baidu Finance research/report items for a stock."""
    http = client or HttpClient(headers={"Referer": "https://gushitong.baidu.com/"})
    payload = http.json(
        "https://finance.pae.baidu.com/vapi/v1/reports",
        params={"code": normalize_code(code), "rn": rn, "pn": pn},
    )
    result = payload.get("Result") or {}
    rows = result.get("body", {}).get("list") or result.get("list") or []
    return dataframe(rows)
