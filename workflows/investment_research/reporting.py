from __future__ import annotations

from core.schema import AgentOpinion, DebateResult, InvestmentDecision, MarketContext, ResearchPlan
from finance.risk import risk_heatmap


def build_report(
    context: MarketContext,
    plan: ResearchPlan,
    opinions: list[AgentOpinion],
    debate: DebateResult,
    decision: InvestmentDecision,
) -> str:
    agent_lines = "\n".join(
        f"- {op.agent}: {op.stance}，评分 {op.score}。{op.summary}" for op in opinions
    )
    bull = "\n".join(f"- {item}" for item in debate.bull_case)
    bear = "\n".join(f"- {item}" for item in debate.bear_case)
    risks = "\n".join(
        f"- {item['label']}: {item['value']} ({item['level']})" for item in risk_heatmap(context)
    )
    sources = "\n".join(
        f"- {item['layer']}: {item['source']} / {item['status']} / {item['detail']}"
        for item in context.lineage
    ) or "- 无数据来源记录"
    warnings = "\n".join(f"- {item}" for item in context.warnings) or "- 暂无明显数据缺口"
    checks = "\n".join(
        f"- {item['name']}: {item['status']}，{item['detail']}"
        for item in context.audit.get("checks", [])
    ) or "- 暂无审查记录"
    calculations = "\n".join(
        f"- {item['metric']}: {item['value']}"
        for item in context.audit.get("calculations", [])[:10]
    ) or "- 暂无计算追踪"
    return f"""# {context.symbol} AI 投委会研究报告

结论：{decision.label}
置信度：{decision.confidence}%
数据质量：{context.data_quality}/100
建议动作：{decision.action}

## 核心论点
{decision.thesis}

## Agent 观点
{agent_lines}

## 正方证据
{bull}

## 反方与风险
{bear}

## 风险热力
{risks}

## 失效条件
{decision.invalidation}

## 风险预算
{decision.risk_budget}

## 审查过程
{checks}

## 指标回溯
{calculations}

## 数据来源
{sources}

## 数据缺口
{warnings}

数据说明：当前版本是研究系统原型，不构成投资建议。真实行情和 SEC 财报优先，无法取得的数据会明确标记或降级。
"""


def influence_graph(context: MarketContext) -> list[dict[str, str]]:
    return [
        {"from": "宏观利率", "to": "估值倍数", "effect": "利率上行压缩久期资产估值"},
        {"from": "盈利预期", "to": context.symbol, "effect": "盈利修正影响安全边际"},
        {"from": "资金流", "to": "价格趋势", "effect": "机构流入强化趋势延续"},
        {"from": "波动率", "to": "风险预算", "effect": "波动扩张降低可承受仓位"},
    ]
