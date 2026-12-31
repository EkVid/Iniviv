"""Stock prices over time, from Yahoo Finance's free data."""

from datetime import datetime, timedelta, timezone
from typing import Literal
from urllib.parse import quote
from zoneinfo import ZoneInfo

import requests
from langchain_core.tools import tool

YAHOO = "https://query1.finance.yahoo.com"
KINDS = {"EQUITY", "ETF", "INDEX", "CRYPTOCURRENCY", "MUTUALFUND"}

# how far back to go, and how far apart the prices are
PERIODS = {
    "1 day": (1, "5m"),
    "1 week": (7, "1d"),
    "1 month": (31, "1d"),
    "3 months": (92, "1d"),
    "6 months": (183, "1d"),
    "1 year": (366, "1d"),
    "5 years": (1827, "1wk"),
}
Period = Literal[
    "1 day", "1 week", "1 month", "3 months", "6 months", "1 year", "5 years"
]


@tool(response_format="content_and_artifact")
def get_stock(company: str, period: Period = "1 week"):
    """Get the price of one stock, fund, index or cryptocurrency over time.

    Use this when the user names a specific company or symbol and asks about
    its stock or price. For the market in general, use get_news instead.

    Args:
        company: The company name or symbol, e.g. Nvidia or NVDA
        period: How far back to look
    """
    # The first value goes to the model, the second is the chart for the page.
    try:
        found = _find(company)
        if not found:
            return f"No stock found for {company}.", None
        chart = _prices(found["symbol"], period)
    except Exception as error:
        return f"Could not get prices from Yahoo Finance: {error}", None
    if not chart:
        return f"No prices found for {found['symbol']} in that period.", None
    return _describe(chart), chart


def _get(path: str, **params) -> dict:
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(YAHOO + path, params=params, headers=headers, timeout=10)
    response.raise_for_status()
    return response.json()


def _find(company: str) -> dict | None:
    matches = _get("/v1/finance/search", q=company, quotesCount=8, newsCount=0)
    for match in matches.get("quotes", []):
        if match.get("quoteType") in KINDS:
            return match
    return None


def _prices(symbol: str, period: str) -> dict | None:
    days, interval = PERIODS[period]
    if period == "1 day":
        when = {"range": "1d"}  # the latest trading day, even on a weekend
    else:
        now = datetime.now(timezone.utc)
        start = (now - timedelta(days=days)).replace(hour=0, minute=0, second=0)
        when = {"period1": int(start.timestamp()), "period2": int(now.timestamp())}

    path = f"/v8/finance/chart/{quote(symbol, safe='')}"
    data = _get(path, interval=interval, **when)["chart"]["result"][0]
    meta = data["meta"]
    zone = ZoneInfo(meta["exchangeTimezoneName"])
    style = "%-I:%M %p" if period == "1 day" else "%b %-d, %Y"
    closes = data["indicators"]["quote"][0].get("close", [])
    points = [
        {"label": datetime.fromtimestamp(t, zone).strftime(style), "price": price}
        for t, price in zip(data.get("timestamp", []), closes)
        if price is not None
    ]
    if len(points) < 2:
        return None

    first, last = points[0]["price"], points[-1]["price"]
    since = points[0]["label"]
    if period == "1 day":  # a day's change is measured from the day before
        first, since = meta["chartPreviousClose"], "the previous close"
    updated = datetime.fromtimestamp(meta["regularMarketTime"], zone)
    return {
        "name": meta.get("longName") or meta.get("shortName") or symbol,
        "symbol": meta["symbol"],
        "exchange": meta.get("fullExchangeName", ""),
        "currency": meta.get("currency") or "",
        "period": period,
        "points": points,
        "price": last,
        "change": last - first,
        "percent": (last - first) / first * 100,
        "since": since,
        "updated": updated.strftime("%b %-d, %-I:%M %p %Z"),
    }


def _describe(chart: dict) -> str:
    points = chart["points"]
    low = min(points, key=lambda p: p["price"])
    high = max(points, key=lambda p: p["price"])
    # written here, because the model sometimes mixes up the numbers
    moved = "up" if chart["change"] >= 0 else "down"
    summary = (
        f"{chart['name']} ({chart['symbol']}) is at {chart['price']:,.2f} "
        f"{chart['currency']}, {moved} {abs(chart['percent']):.1f}% "
        f"since {chart['since']}."
    )
    lines = [
        summary,
        f"Period: {chart['period']}. Updated {chart['updated']}.",
        f"Highest: {high['price']:,.2f} ({high['label']})",
        f"Lowest: {low['price']:,.2f} ({low['label']})",
    ]
    if len(points) <= 8:
        lines += [f"{p['label']}: {p['price']:,.2f}" for p in points]
    lines.append(
        "The user already sees these prices as a chart. Reply with the first "
        "sentence above, word for word. Use the other numbers only if the user "
        "asked for them. Don't explain why the price moved. If the user asks "
        "whether to buy or sell, say you can't give investment advice."
    )
    return "\n".join(lines)
