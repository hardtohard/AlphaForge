from __future__ import annotations

from core.schema import MarketContext


def factor_score(context: MarketContext) -> int:
    momentum = context.metric("return_3m") * 120
    trend = context.metric("ma50_distance") * 180 + context.metric("ma200_distance") * 120
    volatility_penalty = max(0.0, context.metric("volatility_30d") - 0.25) * 70
    drawdown_penalty = abs(min(0.0, context.metric("max_drawdown_6m"))) * 55
    volume = min(12.0, max(-8.0, context.metric("volume_zscore") * 5))
    raw = 50 + momentum + trend + volume - volatility_penalty - drawdown_penalty
    return max(0, min(100, round(raw)))


def momentum_label(context: MarketContext) -> str:
    if context.metric("ma50_distance") > 0 and context.metric("return_3m") > 0.08:
        return "趋势强化"
    if context.metric("ma50_distance") > 0:
        return "趋势修复"
    if context.metric("return_3m") < -0.08:
        return "趋势走弱"
    return "区间震荡"

