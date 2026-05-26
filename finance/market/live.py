from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone


class YahooChartClient:
    def __init__(self, timeout: int = 8) -> None:
        self.timeout = timeout

    def fetch_daily_bars(self, symbol: str, range_: str = "1y") -> list[dict]:
        encoded = urllib.parse.quote(symbol.upper())
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?range={range_}&interval=1d&includePrePost=false"
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "AlphaForgeLocal/0.1 research prototype",
                "Accept": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))

        chart = payload.get("chart", {})
        if chart.get("error"):
            raise ValueError(chart["error"])
        result = chart["result"][0]
        timestamps = result.get("timestamp") or []
        quote = result.get("indicators", {}).get("quote", [{}])[0]
        closes = quote.get("close") or []
        volumes = quote.get("volume") or []

        records: list[dict] = []
        for index, timestamp in enumerate(timestamps):
            close = closes[index] if index < len(closes) else None
            if close is None:
                continue
            volume = volumes[index] if index < len(volumes) else None
            records.append(
                {
                    "date": datetime.fromtimestamp(timestamp, timezone.utc).date().isoformat(),
                    "close": float(close),
                    "volume": float(volume or 0),
                }
            )
        if not records:
            raise ValueError(f"no market bars returned for {symbol}")
        return records

