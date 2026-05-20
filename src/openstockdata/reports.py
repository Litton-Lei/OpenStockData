"""Research report endpoints."""

from __future__ import annotations

from .eastmoney import download_report_record_pdf, eastmoney_reports
from .ths import ths_eps_forecast

__all__ = ["download_report_record_pdf", "eastmoney_reports", "ths_eps_forecast"]
