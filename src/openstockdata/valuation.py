"""Valuation endpoints."""

from __future__ import annotations

import math

from .eastmoney import eastmoney_data_center
from .http import HttpClient
from .utils import normalize_code


def stock_valuation(code: str | int, *, client: HttpClient | None = None):
    """Fetch valuation metrics for a stock from EastMoney."""
    return eastmoney_data_center(
        "RPT_VALUEANALYSIS_DET",
        sort_columns="TRADE_DATE",
        sort_types="-1",
        filter_=f'(SECURITY_CODE="{normalize_code(code)}")',
        client=client,
    )


def forward_pe(price: float, eps_forecast: float) -> float:
    """Return forward PE = price / forecast EPS."""
    if eps_forecast <= 0:
        return float("inf")
    return price / eps_forecast


def pe_digestion(current_pe: float, cagr: float, *, target_pe: float = 30) -> float:
    """Return years needed for PE to fall to target PE at a given CAGR."""
    if current_pe <= target_pe:
        return 0.0
    if cagr <= 0:
        return float("inf")
    return math.log(current_pe / target_pe) / math.log(1 + cagr)


def calc_peg(pe: float, cagr: float) -> float:
    """Return PEG = PE / (CAGR * 100)."""
    if cagr <= 0:
        return float("inf")
    return pe / (cagr * 100)
