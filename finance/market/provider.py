from __future__ import annotations

import json
import os
from pathlib import Path

from core.schema import MarketContext
from finance.market.live_provider import LiveMarketDataProvider


class MarketDataProvider:
    def __init__(self, root: Path) -> None:
        self.path = root / "data" / "samples" / "market_snapshots.json"
        self._data = json.loads(self.path.read_text(encoding="utf-8"))
        self.live = LiveMarketDataProvider()

    def symbols(self) -> list[dict[str, str]]:
        return [
            {
                "symbol": symbol,
                "name": item["name"],
                "sector": item["sector"],
                "as_of": item["as_of"],
            }
            for symbol, item in sorted(self._data.items())
        ]

    def context(self, symbol: str, horizon: str) -> MarketContext:
        key = symbol.upper()
        if key not in self._data:
            key = "TSLA"
        item = self._data[key]
        fallback = MarketContext(
            symbol=key,
            name=item["name"],
            sector=item["sector"],
            as_of=item["as_of"],
            price=float(item["price"]),
            horizon=horizon,
            metrics={k: float(v) for k, v in item["metrics"].items()},
            events=list(item["events"]),
            source=item["source"],
            lineage=[
                {
                    "layer": "all",
                    "source": item["source"],
                    "status": "fallback",
                    "detail": "local demo snapshot",
                }
            ],
            warnings=["当前使用本地 demo snapshot。"],
            data_quality=35,
            audit={
                "mode": "demo",
                "market": {
                    "symbol": key,
                    "status": "fallback",
                    "bar_count": 0,
                    "latest_bars": [],
                },
                "fundamentals": {
                    "status": "fallback",
                    "facts": [],
                    "derived": [],
                },
                "calculations": [{"metric": metric, "value": value} for metric, value in item["metrics"].items()],
                "checks": [
                    {
                        "name": "Demo snapshot",
                        "status": "warn",
                        "detail": "当前使用本地样例数据，只用于产品验证。",
                    }
                ],
            },
        )
        if os.environ.get("ALPHAFORGE_DATA_MODE", "live").lower() == "demo":
            return fallback
        return self.live.context(key, horizon, fallback)
