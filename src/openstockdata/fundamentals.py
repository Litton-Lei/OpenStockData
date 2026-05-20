"""Financial fundamentals endpoints."""

from __future__ import annotations

from typing import Any

from .eastmoney import eastmoney_data_center
from .exceptions import OptionalDependencyError
from .http import HttpClient, dataframe
from .utils import detect_market, normalize_code, tencent_symbol


def financial_abstract(code: str | int, *, client: HttpClient | None = None):
    """Fetch EastMoney financial abstract data for a stock."""
    normalized = normalize_code(code)
    market = detect_market(normalized).upper()
    return eastmoney_data_center(
        "RPT_F10_FINANCE_MAINFINADATA",
        sort_columns="REPORT_DATE",
        sort_types="-1",
        filter_=f'(SECUCODE="{normalized}.{market}")',
        client=client,
    )


def fina_indicator(code: str | int, *, client: HttpClient | None = None):
    """Fetch EastMoney financial indicator data for a stock."""
    return eastmoney_data_center(
        "RPT_F10_FINANCE_GINCOMEQC",
        sort_columns="REPORT_DATE",
        sort_types="-1",
        filter_=f'(SECURITY_CODE="{normalize_code(code)}")',
        client=client,
    )


def latest_report_date(code: str | int, *, client: HttpClient | None = None) -> Any:
    """Return the latest report date from financial abstract data."""
    frame = financial_abstract(code, client=client)
    if frame.empty:
        return None
    for column in ("REPORT_DATE", "REPORTDATE", "date"):
        if column in frame.columns:
            return frame.iloc[0][column]
    return None


def mootdx_daily_bars(code: str | int, *, market: str | None = None):
    """Fetch daily bars through optional ``mootdx`` TDX client."""
    try:
        from mootdx.quotes import Quotes
    except ImportError as exc:
        raise OptionalDependencyError("Install openstockdata[mootdx] to use mootdx endpoints") from exc

    normalized = normalize_code(code)
    symbol = f"{market or ''}{normalized}"
    client = Quotes.factory(market="std")
    data = client.bars(symbol=symbol, frequency=9, offset=0, count=800)
    return dataframe(data.to_dict("records"))


def mootdx_finance(code: str | int):
    """Fetch mootdx finance snapshot. Requires ``openstockdata[mootdx]``."""
    try:
        from mootdx.quotes import Quotes
    except ImportError as exc:
        raise OptionalDependencyError("Install openstockdata[mootdx] to use mootdx endpoints") from exc

    client = Quotes.factory(market="std")
    data = client.finance(symbol=normalize_code(code))
    if hasattr(data, "to_dict"):
        return data.to_dict()
    return data


def mootdx_f10(code: str | int, *, category: str = "最新提示") -> str:
    """Fetch mootdx F10 text. Requires ``openstockdata[mootdx]``."""
    try:
        from mootdx.quotes import Quotes
    except ImportError as exc:
        raise OptionalDependencyError("Install openstockdata[mootdx] to use mootdx endpoints") from exc

    client = Quotes.factory(market="std")
    return client.F10(symbol=normalize_code(code), name=category) or ""


def sina_financial_report(
    code: str | int,
    *,
    report_type: str = "lrb",
    page: int = 1,
    num: int = 20,
    client: HttpClient | None = None,
):
    """Fetch Sina financial statements.

    ``report_type`` accepts ``fzb`` (balance sheet), ``lrb`` (income statement)
    and ``llb`` (cash-flow statement).
    """
    http = client or HttpClient()
    payload = http.json(
        "https://quotes.sina.cn/cn/api/openapi.php/CompanyFinanceService.getFinanceReport2022",
        params={
            "paperCode": tencent_symbol(code),
            "source": report_type,
            "type": "0",
            "page": str(page),
            "num": str(num),
        },
    )
    result = payload.get("result", {}).get("data", {})
    rows = result.get(report_type, [])
    return dataframe(rows if isinstance(rows, list) else [])
