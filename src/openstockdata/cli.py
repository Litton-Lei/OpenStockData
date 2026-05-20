"""Command line interface."""

from __future__ import annotations

import argparse
import json

from .client import StockDataClient


def _print_table(frame) -> None:
    print(frame.to_string(index=False))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="openstockdata")
    parser.add_argument("--timeout", type=int, default=15)
    sub = parser.add_subparsers(dest="command", required=True)

    quote = sub.add_parser("quote", help="fetch Tencent real-time quote")
    quote.add_argument("code")

    bars = sub.add_parser("bars", help="fetch Tencent minute bars")
    bars.add_argument("code")
    bars.add_argument("--scale", type=int, default=1)
    bars.add_argument("--len", type=int, default=240, dest="data_len")

    news = sub.add_parser("news", help="fetch EastMoney stock news")
    news.add_argument("code")
    news.add_argument("--page", type=int, default=1)
    news.add_argument("--page-size", type=int, default=20)

    args = parser.parse_args(argv)
    client = StockDataClient(timeout=args.timeout)
    if args.command == "quote":
        print(json.dumps(client.quote(args.code), ensure_ascii=False, indent=2))
        return 0
    if args.command == "bars":
        _print_table(client.minute_bars(args.code, scale=args.scale, data_len=args.data_len))
        return 0
    if args.command == "news":
        _print_table(client.stock_news(args.code, page=args.page, page_size=args.page_size))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
