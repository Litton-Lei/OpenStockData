"""EastMoney endpoints."""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any

from .exceptions import DataSourceError
from .http import HttpClient, dataframe
from .utils import clean_html, eastmoney_sec_code, fmt_date, jsonp_to_json, normalize_code

REPORT_API = "https://reportapi.eastmoney.com/report/list"
PDF_TPL = "https://pdf.dfcfw.com/pdf/H3_{info_code}_1.pdf"


def eastmoney_data_center(
    report_name: str,
    *,
    columns: str = "ALL",
    page: int = 1,
    page_size: int = 50,
    sort_columns: str | None = None,
    sort_types: str | None = None,
    filter_: str | None = None,
    client: HttpClient | None = None,
):
    """Fetch a table from EastMoney Data Center.

    ``report_name`` follows EastMoney's report identifiers, such as
    ``RPT_LICO_FN_CPD`` for financial reports.
    """
    http = client or HttpClient()
    params: dict[str, Any] = {
        "reportName": report_name,
        "columns": columns,
        "pageNumber": page,
        "pageSize": page_size,
        "source": "WEB",
        "client": "WEB",
    }
    if sort_columns:
        params["sortColumns"] = sort_columns
    if sort_types:
        params["sortTypes"] = sort_types
    if filter_:
        params["filter"] = filter_

    payload = http.json("https://datacenter-web.eastmoney.com/api/data/v1/get", params=params)
    result = payload.get("result") or {}
    rows = result.get("data", [])
    if rows is None:
        raise DataSourceError("EastMoney Data Center returned no data section")
    return dataframe(rows)


def download_report_pdf(
    pdf_url: str,
    out_file: str | Path | None = None,
    *,
    client: HttpClient | None = None,
) -> Path:
    """Download an EastMoney disclosure PDF and return its local path."""
    http = client or HttpClient()
    response = http.get(pdf_url, stream=True)
    if out_file is None:
        filename = pdf_url.rstrip("/").split("/")[-1] or "report.pdf"
        out_file = Path(filename)
    path = Path(out_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as file:
        for chunk in response.iter_content(chunk_size=1024 * 64):
            if chunk:
                file.write(chunk)
    return path


def eastmoney_reports(
    code: str | int,
    *,
    max_pages: int = 5,
    begin_time: str = "2000-01-01",
    end_time: str = "2030-01-01",
    client: HttpClient | None = None,
):
    """Fetch EastMoney research reports for a stock."""
    http = client or HttpClient(headers={"Referer": "https://data.eastmoney.com/"})
    records: list[dict[str, Any]] = []
    for page in range(1, max_pages + 1):
        payload = http.json(
            REPORT_API,
            params={
                "industryCode": "*",
                "pageSize": "100",
                "industry": "*",
                "rating": "*",
                "ratingChange": "*",
                "beginTime": begin_time,
                "endTime": end_time,
                "pageNo": str(page),
                "fields": "",
                "qType": "0",
                "orgCode": "",
                "code": normalize_code(code),
                "rcode": "",
                "p": str(page),
                "pageNum": str(page),
                "pageNumber": str(page),
            },
        )
        rows = payload.get("data") or []
        if not rows:
            break
        records.extend(rows)
        if page >= (payload.get("TotalPage", 1) or 1):
            break
        time.sleep(0.2)
    return dataframe(records)


def download_report_record_pdf(
    record: dict[str, Any],
    target_dir: str | Path = "./reports",
    *,
    client: HttpClient | None = None,
) -> Path | None:
    """Download a PDF for one record returned by ``eastmoney_reports``."""
    info_code = record.get("infoCode") or record.get("INFO_CODE")
    if not info_code:
        return None
    title = re.sub(r'[\\/:*?"<>|]', "_", record.get("title") or record.get("TITLE") or "")[:80]
    org = record.get("orgSName") or record.get("ORG_S_NAME") or "unknown"
    date = str(record.get("publishDate") or record.get("PUBLISH_DATE") or "")[:10]
    out_file = Path(target_dir) / f"{date}_{org}_{title}.pdf"
    return download_report_pdf(PDF_TPL.format(info_code=info_code), out_file, client=client)


def stock_info(code: str | int, *, client: HttpClient | None = None) -> dict[str, Any]:
    """Fetch basic quote/snapshot fields from EastMoney."""
    http = client or HttpClient()
    params = {
        "invt": "2",
        "fltt": "2",
        "fields": "f43,f44,f45,f46,f47,f48,f49,f50,f57,f58,f60,f84,f85,f116,f117,f127,f168,f169,f170,f189",
        "secid": eastmoney_sec_code(code),
    }
    try:
        payload = http.json("https://push2.eastmoney.com/api/qt/stock/get", params=params)
    except Exception:
        payload = http.json("https://push2delay.eastmoney.com/api/qt/stock/get", params=params)
    data = payload.get("data") or {}
    return {
        "code": data.get("f57") or normalize_code(code),
        "name": data.get("f58"),
        "industry": data.get("f127"),
        "latest_price": data.get("f43"),
        "price": data.get("f43"),
        "open": data.get("f46"),
        "high": data.get("f44"),
        "low": data.get("f45"),
        "pre_close": data.get("f60"),
        "volume": data.get("f47"),
        "amount": data.get("f48"),
        "total_shares": data.get("f84"),
        "float_shares": data.get("f85"),
        "turnover_rate": data.get("f168"),
        "change": data.get("f169"),
        "change_percent": data.get("f170"),
        "market_cap": data.get("f116"),
        "mcap": data.get("f116"),
        "free_float_market_cap": data.get("f117"),
        "float_mcap": data.get("f117"),
        "list_date": str(data.get("f189", "")),
        "raw": data,
    }


def stock_fund_flow_120d(code: str | int, *, client: HttpClient | None = None):
    """Fetch up to 120 trading days of EastMoney individual-stock fund flow."""
    http = client or HttpClient()
    params = {
        "lmt": "120",
        "klt": "101",
        "fields1": "f1,f2,f3,f7",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65",
        "secid": eastmoney_sec_code(code),
    }
    try:
        payload = http.json(
            "https://push2delay.eastmoney.com/api/qt/stock/fflow/daykline/get", params=params
        )
        klines = payload.get("data", {}).get("klines") or []
    except Exception:
        try:
            payload = http.json(
                "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get", params=params
            )
            klines = payload.get("data", {}).get("klines") or []
        except Exception:
            from .baidu import baidu_fund_flow_history

            fallback = baidu_fund_flow_history(code, days=120)
            rows = []
            for item in fallback.to_dict("records"):
                rows.append(
                    {
                        "date": item.get("date", ""),
                        "main_net": item.get("main_in", 0),
                        "small_net": item.get("little_net_in", 0),
                        "mid_net": item.get("medium_net_in", 0),
                        "large_net": item.get("large_net_in", 0),
                        "super_net": item.get("super_net_in", 0),
                        "source": "baidu_fund_flow_history",
                    }
                )
            return dataframe(rows)
    fields = [
        "date",
        "main_net",
        "small_net",
        "mid_net",
        "large_net",
        "super_net",
        "main_net_ratio",
        "small_net_ratio",
        "medium_net_ratio",
        "large_net_ratio",
        "super_large_net_ratio",
        "close",
        "change_percent",
    ]
    rows = [dict(zip(fields, line.split(","))) for line in klines]
    return dataframe(rows)


def eastmoney_stock_news(
    code: str | int,
    *,
    page: int = 1,
    page_size: int = 20,
    client: HttpClient | None = None,
):
    """Fetch EastMoney stock-related news."""
    http = client or HttpClient()
    import json

    params = {
        "cb": "jQuery_news",
        "param": json.dumps(
            {
                "uid": "",
                "keyword": normalize_code(code),
                "type": ["cmsArticleWebOld"],
                "client": "web",
                "clientType": "web",
                "clientVersion": "curr",
                "param": {
                    "cmsArticleWebOld": {
                        "searchScope": "default",
                        "sort": "default",
                        "pageIndex": page,
                        "pageSize": page_size,
                        "preTag": "",
                        "postTag": "",
                    }
                },
            },
            separators=(",", ":"),
            ensure_ascii=False,
        ),
    }
    text = http.get("https://search-api-web.eastmoney.com/search/jsonp", params=params).text
    payload = jsonp_to_json(text)
    articles = payload.get("result", {}).get("cmsArticleWebOld", {}).get("list", [])
    rows = [
        {
            "title": clean_html(item.get("title", "")),
            "content": clean_html(item.get("content", ""))[:200],
            "time": item.get("date", ""),
            "source": item.get("mediaName", ""),
            "url": item.get("url", ""),
            "raw": item,
        }
        for item in articles
    ]
    return dataframe(rows)


def global_financial_news(*, page: int = 1, page_size: int = 20, client: HttpClient | None = None):
    """Fetch global finance news from EastMoney rolling-news endpoint."""
    http = client or HttpClient()
    payload = http.json(
        "https://np-weblist.eastmoney.com/comm/web/getFastNewsList",
        params={
            "client": "web",
            "biz": "web_724",
            "fastColumn": "102",
            "sortEnd": "",
            "pageSize": str(page_size),
        },
    )
    data = payload.get("data") or {}
    rows = [
        {
            "title": item.get("title", ""),
            "summary": item.get("summary", "")[:200],
            "time": item.get("showTime", ""),
            "raw": item,
        }
        for item in data.get("fastNewsList", [])
    ]
    return dataframe(rows)


def eastmoney_industry_comparison(
    code: str | int,
    *,
    report_date: str | None = None,
    client: HttpClient | None = None,
):
    """Fetch industry comparison metrics for a stock from EastMoney."""
    report_date = fmt_date(report_date)
    filter_parts = [f'(SECURITY_CODE="{normalize_code(code)}")']
    if report_date:
        filter_parts.append(f'(REPORT_DATE="{report_date}")')
    return eastmoney_data_center(
        "RPT_F10_FINANCE_GMAINOPDATA",
        sort_columns="REPORT_DATE",
        sort_types="-1",
        filter_="".join(filter_parts),
        client=client,
    )
