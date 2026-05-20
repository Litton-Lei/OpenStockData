"""Capital-flow endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta

from .eastmoney import eastmoney_data_center
from .http import HttpClient, dataframe
from .utils import normalize_code


def eastmoney_sector_fund_flow(
    *,
    sector_type: str = "industry",
    client: HttpClient | None = None,
):
    """Fetch EastMoney sector fund-flow ranking.

    ``sector_type`` accepts ``industry``, ``concept`` or ``region``.
    """
    mapping = {
        "industry": "2",
        "concept": "3",
        "region": "1",
    }
    fid = mapping.get(sector_type, sector_type)
    http = client or HttpClient()
    payload = http.json(
        "https://push2delay.eastmoney.com/api/qt/clist/get",
        params={
            "fid": "f62",
            "po": "1",
            "pz": "100",
            "pn": "1",
            "np": "1",
            "fltt": "2",
            "invt": "2",
            "fs": f"m:90+t:{fid}",
            "fields": "f12,f14,f62,f66,f69,f72,f75,f78,f81,f84,f87,f124",
        },
    )
    rows = payload.get("data", {}).get("diff") or []
    return dataframe(rows)


def eastmoney_hsgt_flow(*, client: HttpClient | None = None):
    """Fetch EastMoney northbound/southbound capital-flow summary."""
    return eastmoney_data_center(
        "RPT_MUTUAL_DEAL_STA",
        sort_columns="TRADE_DATE",
        sort_types="-1",
        page_size=100,
        client=client,
    )


def dragon_tiger_board(
    code: str | int,
    trade_date: str,
    *,
    look_back: int = 30,
    client: HttpClient | None = None,
) -> dict:
    """Fetch dragon-tiger board records, seats and institution summary."""
    normalized = normalize_code(code)
    start = datetime.strptime(trade_date, "%Y-%m-%d") - timedelta(days=look_back)
    start_str = start.strftime("%Y-%m-%d")

    records_frame = eastmoney_data_center(
        "RPT_DAILYBILLBOARD_DETAILSNEW",
        filter_=f'(TRADE_DATE>="{start_str}")(TRADE_DATE<="{trade_date}")(SECURITY_CODE="{normalized}")',
        page_size=50,
        sort_columns="TRADE_DATE",
        sort_types="-1",
        client=client,
    )
    records = []
    for row in records_frame.to_dict("records"):
        records.append(
            {
                "date": str(row.get("TRADE_DATE", ""))[:10],
                "reason": row.get("EXPLANATION", ""),
                "net_buy_wan": round((row.get("BILLBOARD_NET_AMT") or 0) / 10000, 1),
                "turnover_pct": round(float(row.get("TURNOVERRATE") or 0), 2),
                "raw": row,
            }
        )

    seats = {"buy": [], "sell": []}
    if records:
        latest_date = records[0]["date"]
        for side, report, sort_column in (
            ("buy", "RPT_BILLBOARD_DAILYDETAILSBUY", "BUY"),
            ("sell", "RPT_BILLBOARD_DAILYDETAILSSELL", "SELL"),
        ):
            frame = eastmoney_data_center(
                report,
                filter_=f'(TRADE_DATE="{latest_date}")(SECURITY_CODE="{normalized}")',
                page_size=10,
                sort_columns=sort_column,
                sort_types="-1",
                client=client,
            )
            for row in frame.to_dict("records")[:5]:
                seats[side].append(
                    {
                        "name": row.get("OPERATEDEPT_NAME", ""),
                        "buy_wan": round((row.get("BUY") or 0) / 10000, 1),
                        "sell_wan": round((row.get("SELL") or 0) / 10000, 1),
                        "net_wan": round((row.get("NET") or 0) / 10000, 1),
                        "raw": row,
                    }
                )

    institution = {}
    inst_frame = eastmoney_data_center(
        "RPT_ORGANIZATION_BUSSINESS",
        filter_=f'(SECURITY_CODE="{normalized}")',
        page_size=1,
        sort_columns="TRADE_DATE",
        sort_types="-1",
        client=client,
    )
    if not inst_frame.empty:
        row = inst_frame.iloc[0].to_dict()
        institution = {
            "buy_count": row.get("BUY_TIMES", 0),
            "sell_count": row.get("SELL_TIMES", 0),
            "net_amount_wan": round((row.get("NET_BUY_AMT") or 0) / 10000, 1),
            "raw": row,
        }

    return {"records": records, "seats": seats, "institution": institution}


def lockup_expiry(
    code: str | int,
    trade_date: str,
    *,
    forward_days: int = 90,
    client: HttpClient | None = None,
) -> dict:
    """Fetch historical and upcoming lock-up share release data."""
    normalized = normalize_code(code)
    history_frame = eastmoney_data_center(
        "RPT_LIFT_STAGE",
        filter_=f'(SECURITY_CODE="{normalized}")',
        page_size=15,
        sort_columns="FREE_DATE",
        sort_types="-1",
        client=client,
    )
    history = [
        {
            "date": str(row.get("FREE_DATE", ""))[:10],
            "type": row.get("LIMITED_STOCK_TYPE", ""),
            "shares": row.get("FREE_SHARES_NUM", 0),
            "ratio": row.get("FREE_RATIO", 0),
            "raw": row,
        }
        for row in history_frame.to_dict("records")
    ]

    end_date = datetime.strptime(trade_date, "%Y-%m-%d") + timedelta(days=forward_days)
    end_str = end_date.strftime("%Y-%m-%d")
    upcoming_frame = eastmoney_data_center(
        "RPT_LIFT_STAGE",
        filter_=f'(SECURITY_CODE="{normalized}")(FREE_DATE>="{trade_date}")(FREE_DATE<="{end_str}")',
        page_size=20,
        sort_columns="FREE_DATE",
        sort_types="1",
        client=client,
    )
    upcoming = [
        {
            "date": str(row.get("FREE_DATE", ""))[:10],
            "type": row.get("LIMITED_STOCK_TYPE", ""),
            "shares": row.get("FREE_SHARES_NUM", 0),
            "ratio": row.get("FREE_RATIO", 0),
            "raw": row,
        }
        for row in upcoming_frame.to_dict("records")
    ]
    return {"history": history, "upcoming": upcoming}


def industry_comparison(*, top_n: int = 20, client: HttpClient | None = None) -> dict:
    """Fetch EastMoney industry board ranking."""
    http = client or HttpClient()
    payload = http.json(
        "https://push2delay.eastmoney.com/api/qt/clist/get",
        params={
            "pn": "1",
            "pz": "100",
            "po": "1",
            "np": "1",
            "fltt": "2",
            "invt": "2",
            "fs": "m:90+t:2",
            "fields": "f2,f3,f4,f12,f13,f14,f104,f105,f128,f136,f140,f141,f207",
        },
    )
    rows = []
    for index, item in enumerate(payload.get("data", {}).get("diff", []), start=1):
        rows.append(
            {
                "rank": index,
                "name": item.get("f14", ""),
                "change_pct": item.get("f3", 0),
                "code": item.get("f12", ""),
                "up_count": item.get("f104", 0),
                "down_count": item.get("f105", 0),
                "leader": item.get("f140", ""),
                "leader_change": item.get("f136", 0),
                "raw": item,
            }
        )
    return {"top": rows[:top_n], "bottom": rows[-top_n:], "total": len(rows)}


def daily_dragon_tiger(
    trade_date: str | None = None,
    *,
    min_net_buy: float | None = None,
    client: HttpClient | None = None,
) -> dict:
    """Fetch all-market dragon-tiger board records for one day."""
    if trade_date is None:
        trade_date = datetime.now().strftime("%Y-%m-%d")
    frame = eastmoney_data_center(
        "RPT_DAILYBILLBOARD_DETAILSNEW",
        filter_=f'(TRADE_DATE>="{trade_date}")(TRADE_DATE<="{trade_date}")',
        page_size=500,
        sort_columns="BILLBOARD_NET_AMT",
        sort_types="-1",
        client=client,
    )
    stocks = []
    for row in frame.to_dict("records"):
        net_buy = (row.get("BILLBOARD_NET_AMT") or 0) / 10000
        if min_net_buy is not None and net_buy < min_net_buy:
            continue
        stocks.append(
            {
                "code": row.get("SECURITY_CODE", ""),
                "name": row.get("SECURITY_NAME_ABBR", ""),
                "reason": row.get("EXPLANATION", ""),
                "close": row.get("CLOSE_PRICE") or 0,
                "change_pct": round(float(row.get("CHANGE_RATE") or 0), 2),
                "net_buy_wan": round(net_buy, 1),
                "buy_wan": round((row.get("BILLBOARD_BUY_AMT") or 0) / 10000, 1),
                "sell_wan": round((row.get("BILLBOARD_SELL_AMT") or 0) / 10000, 1),
                "turnover_pct": round(float(row.get("TURNOVERRATE") or 0), 2),
                "raw": row,
            }
        )
    actual_date = str(frame.iloc[0].get("TRADE_DATE", ""))[:10] if not frame.empty else trade_date
    return {"date": actual_date, "total_records": len(stocks), "stocks": stocks}


def margin_trading(code: str | int, *, page_size: int = 30, client: HttpClient | None = None):
    """Fetch margin-trading detail rows."""
    frame = eastmoney_data_center(
        "RPTA_WEB_RZRQ_GGMX",
        filter_=f'(SCODE="{normalize_code(code)}")',
        page_size=page_size,
        sort_columns="DATE",
        sort_types="-1",
        client=client,
    )
    return dataframe(
        [
            {
                "date": str(row.get("DATE", ""))[:10],
                "rzye": row.get("RZYE", 0),
                "rzmre": row.get("RZMRE", 0),
                "rzche": row.get("RZCHE", 0),
                "rqye": row.get("RQYE", 0),
                "rqmcl": row.get("RQMCL", 0),
                "rqchl": row.get("RQCHL", 0),
                "rzrqye": row.get("RZRQYE", 0),
                "raw": row,
            }
            for row in frame.to_dict("records")
        ]
    )


def block_trade(code: str | int, *, page_size: int = 20, client: HttpClient | None = None):
    """Fetch block-trade records."""
    frame = eastmoney_data_center(
        "RPT_DATA_OCCURTRADE",
        filter_=f'(SECURITY_CODE="{normalize_code(code)}")',
        page_size=page_size,
        sort_columns="TRADE_DATE",
        sort_types="-1",
        client=client,
    )
    rows = []
    for row in frame.to_dict("records"):
        close = row.get("CLOSE_PRICE") or 0
        price = row.get("DEAL_PRICE") or 0
        rows.append(
            {
                "date": str(row.get("TRADE_DATE", ""))[:10],
                "price": price,
                "close": close,
                "premium_pct": round(((price / close - 1) * 100), 2) if close else 0,
                "vol": row.get("DEAL_VOL", 0),
                "amount": row.get("DEAL_AMT", 0),
                "buyer": row.get("BUYER_NAME", ""),
                "seller": row.get("SELLER_NAME", ""),
                "raw": row,
            }
        )
    return dataframe(rows)


def holder_num_change(code: str | int, *, page_size: int = 10, client: HttpClient | None = None):
    """Fetch shareholder count change rows."""
    frame = eastmoney_data_center(
        "RPT_HOLDERNUMLATEST",
        filter_=f'(SECURITY_CODE="{normalize_code(code)}")',
        page_size=page_size,
        sort_columns="END_DATE",
        sort_types="-1",
        client=client,
    )
    return dataframe(
        [
            {
                "date": str(row.get("END_DATE", ""))[:10],
                "holder_num": row.get("HOLDER_NUM", 0),
                "change_num": row.get("HOLDER_NUM_CHANGE", 0),
                "change_ratio": row.get("HOLDER_NUM_RATIO", 0),
                "avg_shares": row.get("AVG_FREE_SHARES", 0),
                "raw": row,
            }
            for row in frame.to_dict("records")
        ]
    )


def dividend_history(code: str | int, *, page_size: int = 20, client: HttpClient | None = None):
    """Fetch dividend and bonus-share history."""
    frame = eastmoney_data_center(
        "RPT_SHAREBONUS_DET",
        filter_=f'(SECURITY_CODE="{normalize_code(code)}")',
        page_size=page_size,
        sort_columns="EX_DIVIDEND_DATE",
        sort_types="-1",
        client=client,
    )
    return dataframe(
        [
            {
                "date": str(row.get("EX_DIVIDEND_DATE", ""))[:10],
                "bonus_rmb": row.get("PRETAX_BONUS_RMB", 0),
                "transfer_ratio": row.get("TRANSFER_RATIO", 0),
                "bonus_ratio": row.get("BONUS_RATIO", 0),
                "plan": row.get("ASSIGN_PROGRESS", ""),
                "raw": row,
            }
            for row in frame.to_dict("records")
        ]
    )
