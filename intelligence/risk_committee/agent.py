from __future__ import annotations

from core.agents import BaseAgent
from core.schema import AgentOpinion, MarketContext, ResearchPlan
from finance.risk.engine import portfolio_risk_score, risk_items


class RiskCommitteeAgent(BaseAgent):
    name = "Risk Committee Agent"
    philosophy = "先活下来，再谈收益"
    focus = ["最大回撤", "波动率", "Beta", "盈利下修", "失效条件"]

    def analyze(self, context: MarketContext, plan: ResearchPlan) -> AgentOpinion:
        risk_score = portfolio_risk_score(context)
        score = max(0, min(100, 100 - risk_score))
        risks = risk_items(context)
        evidence = [
            self.evidence("组合风险分", risk_score, "分数越高，越需要压低仓位或等待确认。", 0.70),
            self.evidence("6 个月最大回撤", f"{context.metric('max_drawdown_6m') * 100:.1f}%", "深回撤会降低策略容错率。", 0.66),
            self.evidence("Beta", f"{context.metric('beta'):.2f}", "市场冲击会通过 Beta 放大到组合。", 0.60),
            self.evidence("盈利修正", f"{context.metric('earnings_revision_3m') * 100:.1f}%", "盈利预期方向决定估值能否扩张。", 0.63),
        ]
        if not risks:
            risks.append(self.risk("尾部风险", 4, "没有明显单点风险，但仍需控制仓位和事件暴露。", "事件日波动和指数相关性"))
        return AgentOpinion(
            agent=self.name,
            philosophy=self.philosophy,
            stance=self.stance_from_score(score),
            score=score,
            confidence=72,
            summary=f"风险委员会把风险分评为 {risk_score}，对应可承担评分 {score}。",
            evidence=evidence,
            risks=risks,
            watchlist=["最大回撤", "Beta", "盈利预期修正", "事件日波动"],
        )

