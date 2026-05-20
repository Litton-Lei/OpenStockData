import os

import pytest

from openstockdata import (
    StockDataClient,
    baidu_kline_with_ma,
    calc_peg,
    cls_telegraph,
    cninfo_announcements,
    dividend_history,
    eastmoney_reports,
    financial_abstract,
    forward_pe,
    global_financial_news,
    industry_comparison,
    realtime_quote,
    sina_financial_report,
    stock_fund_flow_120d,
    stock_info,
    ths_hot_reason,
)

pytestmark = pytest.mark.skipif(
    os.environ.get("OPENSTOCKDATA_LIVE") != "1",
    reason="set OPENSTOCKDATA_LIVE=1 to run live upstream integration tests",
)


def assert_frame_like(frame):
    assert hasattr(frame, "columns")


def test_live_market_quotes():
    quote = realtime_quote("600519")
    assert quote["code"] == "600519"
    assert quote["name"]

    client = StockDataClient()
    index = client.index_quote("000001")
    assert index["code"] == "000001"
    assert index["name"]


def test_live_baidu_kline():
    frame = baidu_kline_with_ma("600519")
    assert_frame_like(frame)
    assert not frame.empty


def test_live_eastmoney_stock_and_reports():
    info = stock_info("600519")
    assert info["code"] == "600519"
    assert info["name"]

    flow = stock_fund_flow_120d("600519")
    assert_frame_like(flow)
    assert not flow.empty

    reports = eastmoney_reports("600519", max_pages=1)
    assert_frame_like(reports)


def test_live_signals_and_capital():
    hot = ths_hot_reason()
    assert_frame_like(hot)

    industry = industry_comparison(top_n=5)
    assert industry["total"] >= 0

    dividends = dividend_history("600519", page_size=5)
    assert_frame_like(dividends)


def test_live_news_fundamentals_and_announcements():
    cls = cls_telegraph(limit=5)
    assert_frame_like(cls)

    global_news = global_financial_news(page_size=5)
    assert_frame_like(global_news)

    abstract = financial_abstract("600519")
    assert_frame_like(abstract)

    sina = sina_financial_report("600519", report_type="lrb", num=5)
    assert_frame_like(sina)

    cninfo = cninfo_announcements("600519", page_size=5)
    assert_frame_like(cninfo)


def test_valuation_formulas():
    assert forward_pe(30, 2) == 15
    assert calc_peg(30, 0.3) == 1
