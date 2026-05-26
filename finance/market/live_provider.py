from __future__ import annotations

from datetime import date

from core.schema import MarketContext
from finance.fundamentals import SECFundamentalsClient
from finance.market.live import YahooChartClient
from finance.market.metrics import compute_market_metrics


class LiveMarketDataProvider:
    def __init__(self) -> None:
        self.chart = YahooChartClient()
        self.sec = SECFundamentalsClient()

    def context(self, symbol: str, horizon: str, fallback: MarketContext) -> MarketContext:
        lineage: list[dict[str, str]] = []
        warnings: list[str] = []
        events: list[dict[str, str]] = []
        audit: dict = {
            "mode": "live",
            "market": {},
            "fundamentals": {},
            "calculations": [],
            "checks": [],
        }
        quality = 0

        try:
            bars = self.chart.fetch_daily_bars(symbol)
            benchmark = self.chart.fetch_daily_bars("SPY") if symbol.upper() != "SPY" else bars
            market_metrics = compute_market_metrics(bars, benchmark)
            audit["market"] = self._market_audit(symbol, bars, market_metrics)
            quality += 42
            lineage.append(
                {
                    "layer": "market",
                    "source": "Yahoo Finance chart API",
                    "status": "live",
                    "detail": f"{len(bars)} daily bars",
                }
            )
        except Exception as exc:
            market_metrics = {
                key: fallback.metrics[key]
                for key in [
                    "return_1m",
                    "return_3m",
                    "ma50_distance",
                    "ma200_distance",
                    "rsi14",
                    "volume_zscore",
                    "volatility_30d",
                    "max_drawdown_6m",
                    "beta",
                    "correlation_spy",
                ]
                if key in fallback.metrics
            }
            market_metrics["price"] = fallback.price
            warnings.append(f"实时行情获取失败，降级到本地 snapshot：{exc}")
            audit["market"] = {
                "symbol": symbol.upper(),
                "status": "fallback",
                "error": str(exc),
                "latest_bars": [],
            }
            lineage.append(
                {
                    "layer": "market",
                    "source": fallback.source,
                    "status": "fallback",
                    "detail": "local demo snapshot",
                }
            )

        price = float(market_metrics.pop("price", fallback.price))

        try:
            fundamentals = self.sec.fetch_metrics(symbol, price=price)
            financial_metrics = fundamentals.metrics
            events.extend(fundamentals.events)
            warnings.extend(fundamentals.warnings)
            audit["fundamentals"] = fundamentals.audit
            if financial_metrics:
                quality += 38
                lineage.append(
                    {
                        "layer": "fundamentals",
                        "source": fundamentals.source_detail,
                        "status": "live",
                        "detail": "annual facts extracted",
                    }
                )
            else:
                raise ValueError("empty SEC metrics")
        except Exception as exc:
            financial_metrics = {
                key: fallback.metrics[key]
                for key in [
                    "pe_fwd",
                    "ps",
                    "gross_margin",
                    "free_cash_flow_margin",
                    "debt_to_equity",
                    "revenue_growth_yoy",
                    "earnings_revision_3m",
                    "sentiment",
                    "short_interest",
                    "institutional_flow_20d",
                ]
                if key in fallback.metrics
            }
            events.extend(fallback.events)
            warnings.append(f"SEC 财报获取失败，降级到本地 snapshot：{exc}")
            audit["fundamentals"] = {
                "status": "fallback",
                "error": str(exc),
                "derived": [],
                "facts": [],
            }
            lineage.append(
                {
                    "layer": "fundamentals",
                    "source": fallback.source,
                    "status": "fallback",
                    "detail": "local demo snapshot",
                }
            )

        if any(item["status"] == "fallback" for item in lineage):
            quality = min(quality, 58)
        metrics = {**market_metrics, **financial_metrics}
        metrics["data_quality"] = float(quality)
        audit["calculations"] = self._calculation_audit(metrics)
        audit["checks"] = self._checks(audit, warnings, quality)

        source = "live_market_sec" if quality >= 70 else "mixed_live_fallback"
        return MarketContext(
            symbol=symbol.upper(),
            name=fallback.name,
            sector=fallback.sector,
            as_of="live where available",
            price=price,
            horizon=horizon,
            metrics=metrics,
            events=events or fallback.events,
            source=source,
            lineage=lineage,
            warnings=warnings,
            data_quality=quality,
            audit=audit,
        )

    def _market_audit(self, symbol: str, bars: list[dict], metrics: dict[str, float]) -> dict:
        latest = bars[-1]
        previous = bars[-2] if len(bars) >= 2 else None
        latest_date = latest["date"]
        try:
            recency_days = (date.today() - date.fromisoformat(latest_date)).days
        except ValueError:
            recency_days = None
        return {
            "symbol": symbol.upper(),
            "status": "live",
            "bar_count": len(bars),
            "latest_date": latest_date,
            "latest_close": latest["close"],
            "previous_close": previous["close"] if previous else None,
            "recency_days": recency_days,
            "latest_bars": bars[-12:],
            "derived": [
                {"metric": "return_1m", "value": metrics.get("return_1m"), "formula": "close[-1] / close[-22] - 1"},
                {"metric": "return_3m", "value": metrics.get("return_3m"), "formula": "close[-1] / close[-64] - 1"},
                {"metric": "ma50_distance", "value": metrics.get("ma50_distance"), "formula": "close[-1] / mean(close[-50:]) - 1"},
                {"metric": "volatility_30d", "value": metrics.get("volatility_30d"), "formula": "stdev(daily_returns[-30:]) * sqrt(252)"},
                {"metric": "max_drawdown_6m", "value": metrics.get("max_drawdown_6m"), "formula": "min(close / rolling_peak - 1) over 126 bars"},
                {"metric": "beta", "value": metrics.get("beta"), "formula": "cov(asset, SPY) / var(SPY), trailing aligned returns"},
            ],
        }

    def _calculation_audit(self, metrics: dict[str, float]) -> list[dict[str, object]]:
        ordered = [
            "price",
            "return_1m",
            "return_3m",
            "ma50_distance",
            "ma200_distance",
            "volatility_30d",
            "max_drawdown_6m",
            "beta",
            "pe_fwd",
            "ps",
            "revenue_growth_yoy",
            "gross_margin",
            "free_cash_flow_margin",
            "debt_to_equity",
        ]
        return [{"metric": key, "value": metrics[key]} for key in ordered if key in metrics]

    def _checks(self, audit: dict, warnings: list[str], quality: int) -> list[dict[str, str]]:
        market = audit.get("market", {})
        fundamentals = audit.get("fundamentals", {})
        checks = [
            {
                "name": "行情数据可用性",
                "status": "pass" if market.get("status") == "live" and market.get("bar_count", 0) >= 120 else "warn",
                "detail": f"{market.get('bar_count', 0)} 根日线，最近交易日 {market.get('latest_date', 'unknown')}",
            },
            {
                "name": "行情新鲜度",
                "status": "pass" if market.get("recency_days") is not None and market.get("recency_days") <= 7 else "warn",
                "detail": f"最近行情距离当前日期 {market.get('recency_days', 'unknown')} 天",
            },
            {
                "name": "财报事实可用性",
                "status": "pass" if fundamentals.get("facts") else "warn",
                "detail": f"SEC filing date: {fundamentals.get('latest_filing_date', 'unknown')}",
            },
            {
                "name": "缺口显式标记",
                "status": "pass" if warnings else "pass",
                "detail": "；".join(warnings) if warnings else "没有发现必须提示的数据缺口",
            },
            {
                "name": "综合数据质量",
                "status": "pass" if quality >= 70 else "warn",
                "detail": f"data_quality={quality}/100",
            },
        ]
        return checks
