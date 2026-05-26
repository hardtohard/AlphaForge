from __future__ import annotations

from core.schema import MarketContext


def valuation_score(context: MarketContext) -> int:
    pe = context.metric("pe_fwd")
    ps = context.metric("ps")
    growth = context.metric("revenue_growth_yoy")
    fcf = context.metric("free_cash_flow_margin")
    margin = context.metric("gross_margin")

    raw = 68
    if pe > 0:
        growth_adjusted_pe = pe / max(growth * 100, 1.0)
        raw -= min(28, max(0, pe - 22) * 0.38)
        raw -= min(18, max(0, growth_adjusted_pe - 2.2) * 4.5)
    else:
        raw -= 14
    if ps > 0:
        raw -= min(18, max(0, ps - 5) * 1.7)
    else:
        raw -= 8
    raw += min(12, fcf * 90)
    raw += min(10, margin * 18)
    return max(0, min(100, round(raw)))


def quality_score(context: MarketContext) -> int:
    fcf = context.metric("free_cash_flow_margin")
    margin = context.metric("gross_margin")
    debt = context.metric("debt_to_equity")
    revisions = context.metric("earnings_revision_3m")
    raw = 48 + fcf * 120 + margin * 55 - debt * 12 + revisions * 90
    return max(0, min(100, round(raw)))
