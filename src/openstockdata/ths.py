"""Tonghuashun/iFinD public endpoints."""

from __future__ import annotations

from datetime import date as date_cls
from pathlib import Path

from .http import HttpClient, dataframe

THS_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "Chrome/117.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.10jqka.com.cn/",
}


def ths_eps_forecast(code: str | int, *, client: HttpClient | None = None):
    """Fetch Tonghuashun consensus EPS forecast table."""
    import pandas as pd

    http = client or HttpClient(headers={"Referer": "https://basic.10jqka.com.cn/"})
    response = http.get(f"https://basic.10jqka.com.cn/new/{code}/worth.html")
    response.encoding = "gbk"
    tables = pd.read_html(response.text)
    for table in tables:
        columns = [str(column) for column in table.columns]
        if any("每股收益" in column or "均值" in column for column in columns):
            return table
    return tables[0] if tables else pd.DataFrame()


def ths_hot_rank(*, client: HttpClient | None = None):
    """Fetch Tonghuashun hot-rank data."""
    http = client or HttpClient(headers={"Referer": "https://www.10jqka.com.cn/"})
    payload = http.json("https://eq.10jqka.com.cn/open/api/hot_list/v1/hot_stock/a/hour/data.txt")
    rows = payload.get("data", {}).get("stock_list") or payload.get("data") or []
    return dataframe(rows)


def ths_hot_reason(date: str | None = None, *, client: HttpClient | None = None):
    """Fetch Tonghuashun strong-stock reason tags for a trading day."""
    if date is None:
        date = date_cls.today().strftime("%Y-%m-%d")
    http = client or HttpClient(headers=THS_HEADERS)
    payload = http.json(
        f"http://zx.10jqka.com.cn/event/api/getharden/date/{date}/orderby/date/orderway/desc/charset/GBK/"
    )
    if payload.get("errocode", 0) != 0:
        return dataframe([])
    frame = dataframe(payload.get("data") or [])
    if frame.empty:
        return frame
    return frame.rename(
        columns={
            "name": "name",
            "code": "code",
            "reason": "reason",
            "close": "close",
            "zhangdie": "change",
            "zhangfu": "change_pct",
            "huanshou": "turnover_pct",
            "chengjiaoe": "amount",
            "chengjiaoliang": "volume",
            "ddejingliang": "large_order_net",
            "market": "market",
        }
    )


def hsgt_realtime(*, client: HttpClient | None = None):
    """Fetch Tonghuashun northbound minute-level flow data."""
    http = client or HttpClient(
        headers={
            **THS_HEADERS,
            "Host": "data.hexin.cn",
            "Referer": "https://data.hexin.cn/",
        }
    )
    payload = http.json("https://data.hexin.cn/market/hsgtApi/method/dayChart/")
    times = payload.get("time", [])
    hgt = payload.get("hgt", [])
    sgt = payload.get("sgt", [])
    n = len(times)
    return dataframe(
        {
            "time": times,
            "hgt_yi": hgt[:n] + [None] * max(0, n - len(hgt)),
            "sgt_yi": sgt[:n] + [None] * max(0, n - len(sgt)),
        }
    )


def northbound_cache_path() -> Path:
    """Return the local northbound CSV cache path."""
    path = Path.home() / ".openstockdata" / "cache" / "northbound_daily.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def ths_dragon_tiger(*, date: str | None = None, client: HttpClient | None = None):
    """Fetch dragon-tiger data through the maintained EastMoney endpoint."""
    from .capital import daily_dragon_tiger

    data = daily_dragon_tiger(date, client=client)
    return dataframe(data.get("stocks", []))


def ths_hsgt_funds(*, client: HttpClient | None = None):
    """Fetch Tonghuashun northbound minute-level funds data."""
    return hsgt_realtime(client=client)
