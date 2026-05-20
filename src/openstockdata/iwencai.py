"""iWencai query support."""

from __future__ import annotations

import os
import secrets

from .exceptions import ConfigurationError, DataSourceError
from .http import HttpClient, dataframe

IWENCAI_BASE = "https://openapi.iwencai.com"


def _claw_headers(call_type: str = "normal") -> dict[str, str]:
    return {
        "X-Claw-Call-Type": call_type,
        "X-Claw-Skill-Id": "report-search",
        "X-Claw-Skill-Version": "2.0.0",
        "X-Claw-Plugin-Id": "none",
        "X-Claw-Plugin-Version": "none",
        "X-Claw-Trace-Id": secrets.token_hex(32),
    }


def _iwencai_headers(api_key: str | None = None) -> dict[str, str]:
    key = api_key or os.environ.get("IWENCAI_API_KEY", "")
    if not key:
        raise ConfigurationError("IWENCAI_API_KEY is required for iwencai OpenAPI endpoints")
    return {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        **_claw_headers(),
    }


def iwencai_search(
    query: str,
    *,
    channel: str = "report",
    size: int = 50,
    api_key: str | None = None,
    base_url: str | None = None,
    client: HttpClient | None = None,
):
    """Search iwencai OpenAPI semantic channels: report, announcement or news."""
    http = client or HttpClient()
    payload = http.post_json(
        f"{base_url or os.environ.get('IWENCAI_BASE_URL', IWENCAI_BASE)}/v1/comprehensive/search",
        json={
            "channels": [channel],
            "app_id": "AIME_SKILL",
            "query": query,
            "size": size,
        },
        headers=_iwencai_headers(api_key),
    )
    if payload.get("status_code", 0) != 0:
        raise DataSourceError(f"iwencai error: {payload.get('status_msg', '')}")
    return dataframe(payload.get("data") or [])


def iwencai_query(
    query: str,
    *,
    page: int = 1,
    per_page: int = 50,
    api_key: str | None = None,
    base_url: str | None = None,
    client: HttpClient | None = None,
):
    """Run an iwencai OpenAPI query-to-data request."""
    http = client or HttpClient()
    payload = http.post_json(
        f"{base_url or os.environ.get('IWENCAI_BASE_URL', IWENCAI_BASE)}/v1/query2data",
        json={
            "query": query,
            "page": str(page),
            "limit": str(per_page),
            "is_cache": "1",
            "expand_index": "true",
        },
        headers=_iwencai_headers(api_key),
    )
    if payload.get("status_code", 0) != 0:
        raise DataSourceError(f"iwencai error: {payload.get('status_msg', '')}")
    data = payload.get("data") or {}
    if isinstance(data, dict):
        rows = data.get("datas") or data.get("data") or []
    else:
        rows = data
    return dataframe(rows)
