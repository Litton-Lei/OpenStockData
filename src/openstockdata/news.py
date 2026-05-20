"""News endpoints."""

from __future__ import annotations

from .eastmoney import global_financial_news
from .http import HttpClient, dataframe


def cls_telegraph(*, limit: int = 50, client: HttpClient | None = None):
    """Fetch Cailianpress telegraph items."""
    http = client or HttpClient(headers={"Referer": "https://www.cls.cn/"})
    payload = http.json(
        "https://www.cls.cn/nodeapi/telegraphList",
        params={"rn": str(limit), "page": "1"},
    )
    rows = [
        {
            "title": item.get("title", "") or item.get("brief", ""),
            "content": item.get("content", "") or item.get("brief", ""),
            "time": item.get("ctime", ""),
            "raw": item,
        }
        for item in payload.get("data", {}).get("roll_data", [])
    ]
    return dataframe(rows)
