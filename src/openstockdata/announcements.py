"""Announcement endpoints."""

from __future__ import annotations

from .eastmoney import eastmoney_data_center
from .http import HttpClient, dataframe
from .utils import detect_market, normalize_code


def announcements(
    code: str | int | None = None,
    *,
    page: int = 1,
    page_size: int = 50,
    category: str | None = None,
    client: HttpClient | None = None,
):
    """Fetch listed-company announcements from EastMoney."""
    filters = []
    if code is not None:
        filters.append(f'(SECURITY_CODE="{normalize_code(code)}")')
    if category:
        filters.append(f'(NOTICE_TYPE="{category}")')
    return eastmoney_data_center(
        "RPT_LICO_FN_CPD",
        page=page,
        page_size=page_size,
        sort_columns="NOTICE_DATE",
        sort_types="-1",
        filter_="".join(filters) or None,
        client=client,
    )


def cninfo_announcements(
    code: str | int,
    *,
    page: int = 1,
    page_size: int = 30,
    category: str = "",
    client: HttpClient | None = None,
):
    """Search CNINFO full-text announcements."""
    normalized = normalize_code(code)
    plate = detect_market(code)
    http = client or HttpClient(
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": "https://www.cninfo.com.cn/new/disclosure",
            "Origin": "https://www.cninfo.com.cn",
        }
    )
    payload = http.post_json(
        "https://www.cninfo.com.cn/new/hisAnnouncement/query",
        data={
            "stock": f"{normalized},{plate}",
            "tabName": "fulltext",
            "pageSize": str(page_size),
            "pageNum": str(page),
            "column": plate.upper() + "E",
            "category": category,
            "plate": "",
            "seDate": "",
            "searchkey": "",
            "secid": "",
            "sortName": "",
            "sortType": "",
            "isHLtitle": "true",
        },
    )
    rows = [
        {
            "title": item.get("announcementTitle", ""),
            "type": item.get("announcementTypeName", ""),
            "date": item.get("announcementTime", ""),
            "url": (
                "https://www.cninfo.com.cn/new/disclosure/detail"
                f"?annoId={item.get('announcementId', '')}"
            ),
            "pdf_url": (
                "https://static.cninfo.com.cn/"
                f"{item.get('adjunctUrl', '')}"
            )
            if item.get("adjunctUrl")
            else "",
            "raw": item,
        }
        for item in payload.get("announcements", []) or []
    ]
    return dataframe(rows)
