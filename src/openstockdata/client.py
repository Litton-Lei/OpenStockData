"""Object-oriented client facade."""

from __future__ import annotations

from . import baidu, capital, eastmoney, fundamentals, iwencai, news, tencent, ths, valuation
from .announcements import announcements as fetch_announcements, cninfo_announcements
from .http import HttpClient


class StockDataClient:
    """Convenience facade sharing one HTTP session across endpoint calls."""

    def __init__(self, *, timeout: int = 15, trust_env: bool = False) -> None:
        self.http = HttpClient(timeout=timeout, trust_env=trust_env)

    def quote(self, code: str | int):
        return tencent.realtime_quote(code, client=self.http)

    def quotes(self, codes, *, asset_type: str = "stock"):
        return tencent.realtime_quotes(codes, asset_type=asset_type, client=self.http)

    def index_quote(self, code: str | int):
        return tencent.index_quote(code, client=self.http)

    def stock_info(self, code: str | int):
        return eastmoney.stock_info(code, client=self.http)

    def minute_bars(self, code: str | int, *, scale: int = 1, data_len: int = 240):
        return tencent.minute_bars(code, scale=scale, data_len=data_len, client=self.http)

    def stock_fund_flow_120d(self, code: str | int):
        return eastmoney.stock_fund_flow_120d(code, client=self.http)

    def stock_news(self, code: str | int, *, page: int = 1, page_size: int = 20):
        return eastmoney.eastmoney_stock_news(code, page=page, page_size=page_size, client=self.http)

    def reports(self, code: str | int, **kwargs):
        return eastmoney.eastmoney_reports(code, client=self.http, **kwargs)

    def global_news(self, *, page: int = 1, page_size: int = 20):
        return eastmoney.global_financial_news(page=page, page_size=page_size, client=self.http)

    def cls_telegraph(self, *, limit: int = 50):
        return news.cls_telegraph(limit=limit, client=self.http)

    def announcements(self, code: str | int | None = None, **kwargs):
        return fetch_announcements(code, client=self.http, **kwargs)

    def cninfo_announcements(self, code: str | int, **kwargs):
        return cninfo_announcements(code, client=self.http, **kwargs)

    def financial_abstract(self, code: str | int):
        return fundamentals.financial_abstract(code, client=self.http)

    def fina_indicator(self, code: str | int):
        return fundamentals.fina_indicator(code, client=self.http)

    def valuation(self, code: str | int):
        return valuation.stock_valuation(code, client=self.http)

    def iwencai(self, query: str, **kwargs):
        return iwencai.iwencai_query(query, client=self.http, **kwargs)

    def iwencai_search(self, query: str, **kwargs):
        return iwencai.iwencai_search(query, client=self.http, **kwargs)

    def baidu_hotrank(self, **kwargs):
        return baidu.baidu_hotrank(client=self.http, **kwargs)

    def baidu_reports(self, code: str | int, **kwargs):
        return baidu.baidu_report_search(code, client=self.http, **kwargs)

    def baidu_kline(self, code: str | int, **kwargs):
        return baidu.baidu_kline_with_ma(code, client=self.http, **kwargs)

    def baidu_concepts(self, code: str | int):
        return baidu.baidu_concept_blocks(code, client=self.http)

    def baidu_fund_flow_history(self, code: str | int, **kwargs):
        return baidu.baidu_fund_flow_history(code, client=self.http, **kwargs)

    def ths_hot_rank(self):
        return ths.ths_hot_rank(client=self.http)

    def ths_hot_reason(self, **kwargs):
        return ths.ths_hot_reason(client=self.http, **kwargs)

    def ths_eps_forecast(self, code: str | int):
        return ths.ths_eps_forecast(code, client=self.http)

    def hsgt_realtime(self):
        return ths.hsgt_realtime(client=self.http)

    def ths_dragon_tiger(self, **kwargs):
        return ths.ths_dragon_tiger(client=self.http, **kwargs)

    def ths_hsgt_funds(self):
        return ths.ths_hsgt_funds(client=self.http)

    def sector_fund_flow(self, *, sector_type: str = "industry"):
        return capital.eastmoney_sector_fund_flow(sector_type=sector_type, client=self.http)

    def hsgt_flow(self):
        return capital.eastmoney_hsgt_flow(client=self.http)

    def dragon_tiger_board(self, code: str | int, trade_date: str, **kwargs):
        return capital.dragon_tiger_board(code, trade_date, client=self.http, **kwargs)

    def daily_dragon_tiger(self, **kwargs):
        return capital.daily_dragon_tiger(client=self.http, **kwargs)

    def lockup_expiry(self, code: str | int, trade_date: str, **kwargs):
        return capital.lockup_expiry(code, trade_date, client=self.http, **kwargs)

    def industry_comparison(self, **kwargs):
        return capital.industry_comparison(client=self.http, **kwargs)

    def margin_trading(self, code: str | int, **kwargs):
        return capital.margin_trading(code, client=self.http, **kwargs)

    def block_trade(self, code: str | int, **kwargs):
        return capital.block_trade(code, client=self.http, **kwargs)

    def holder_num_change(self, code: str | int, **kwargs):
        return capital.holder_num_change(code, client=self.http, **kwargs)

    def dividend_history(self, code: str | int, **kwargs):
        return capital.dividend_history(code, client=self.http, **kwargs)
