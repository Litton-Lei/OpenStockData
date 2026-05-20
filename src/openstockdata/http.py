"""HTTP helpers."""

from __future__ import annotations

from typing import Any, Mapping

import requests

from .exceptions import DataSourceError

DEFAULT_TIMEOUT = 15
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


class HttpClient:
    """Small requests wrapper with stock-data friendly defaults."""

    def __init__(
        self,
        *,
        timeout: int = DEFAULT_TIMEOUT,
        headers: Mapping[str, str] | None = None,
        session: requests.Session | None = None,
        trust_env: bool = False,
    ) -> None:
        self.timeout = timeout
        self.session = session or requests.Session()
        self.session.trust_env = trust_env
        self.session.headers.update(DEFAULT_HEADERS)
        if headers:
            self.session.headers.update(headers)

    def get(self, url: str, **kwargs: Any) -> requests.Response:
        kwargs.setdefault("timeout", self.timeout)
        response = self.session.get(url, **kwargs)
        response.raise_for_status()
        return response

    def post(self, url: str, **kwargs: Any) -> requests.Response:
        kwargs.setdefault("timeout", self.timeout)
        response = self.session.post(url, **kwargs)
        response.raise_for_status()
        return response

    def json(self, url: str, **kwargs: Any) -> Any:
        response = self.get(url, **kwargs)
        try:
            return response.json()
        except ValueError as exc:
            raise DataSourceError(f"invalid JSON returned by {url}") from exc

    def post_json(self, url: str, **kwargs: Any) -> Any:
        response = self.post(url, **kwargs)
        try:
            return response.json()
        except ValueError as exc:
            raise DataSourceError(f"invalid JSON returned by {url}") from exc


def dataframe(rows: Any):
    """Build a pandas DataFrame lazily so importing the package stays lightweight."""
    import pandas as pd

    return pd.DataFrame(rows)
