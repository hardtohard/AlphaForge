from __future__ import annotations

from core.schema import MarketContext, RiskItem


def portfolio_risk_score(context: MarketContext) -> int:
    vol = context.metric("volatility_30d")
    drawdown = abs(context.metric("max_drawdown_6m"))
    beta = context.metric("beta")
    revision = min(0.0, context.metric("earnings_revision_3m"))
    raw = 25 + vol * 40 + drawdown * 55 + max(0.0, beta - 1.0) * 16 + abs(revision) * 80
    return max(0, min(100, round(raw)))


def risk_heatmap(context: MarketContext) -> list[dict[str, object]]:
    risk = portfolio_risk_score(context)
    return [
        {"label": "波动率", "value": round(context.metric("volatility_30d") * 100, 1), "level": _level(context.metric("volatility_30d"), 0.22, 0.42)},
        {"label": "回撤", "value": round(abs(context.metric("max_drawdown_6m")) * 100, 1), "level": _level(abs(context.metric("max_drawdown_6m")), 0.12, 0.26)},
        {"label": "Beta", "value": round(context.metric("beta"), 2), "level": _level(context.metric("beta"), 0.9, 1.45)},
        {"label": "盈利修正", "value": round(context.metric("earnings_revision_3m") * 100, 1), "level": _revision_level(context.metric("earnings_revision_3m"))},
        {"label": "组合风险", "value": risk, "level": _level(risk, 42, 68)},
    ]


def risk_items(context: MarketContext) -> list[RiskItem]:
    items: list[RiskItem] = []
    if context.metric("volatility_30d") > 0.38:
        items.append(RiskItem("波动率扩张", 8, "短期波动率高于稳态区间，仓位容错率下降。", "30 日波动率回落到 35% 以下"))
    if abs(context.metric("max_drawdown_6m")) > 0.22:
        items.append(RiskItem("回撤压力", 7, "过去 6 个月最大回撤较深，趋势破坏后修复成本较高。", "回撤修复到 18% 以内"))
    if context.metric("beta") > 1.45:
        items.append(RiskItem("市场敏感度", 7, "Beta 偏高，宏观利率或指数冲击会被放大。", "Beta 或相关性下降"))
    if context.metric("earnings_revision_3m") < -0.02:
        items.append(RiskItem("盈利预期下修", 6, "分析师盈利预期下修会压制估值扩张。", "盈利修正转正"))
    return items


def _level(value: float, medium: float, high: float) -> str:
    if value >= high:
        return "high"
    if value >= medium:
        return "medium"
    return "low"


def _revision_level(value: float) -> str:
    if value < -0.03:
        return "high"
    if value < 0:
        return "medium"
    return "low"

