from __future__ import annotations

from core.agents import BaseAgent
from core.schema import AgentOpinion, MarketContext, ResearchPlan


class SorosReflexivityAgent(BaseAgent):
    name = "Soros Reflexivity Agent"
    philosophy = "反身性、叙事、资金流和市场预期"
    focus = ["情绪", "资金流", "事件催化", "预期差", "拥挤度"]

    def analyze(self, context: MarketContext, plan: ResearchPlan) -> AgentOpinion:
        sentiment = context.metric("sentiment")
        flow = context.metric("institutional_flow_20d")
        short_interest = context.metric("short_interest")
        revision = context.metric("earnings_revision_3m")
        raw = 45 + sentiment * 24 + flow * 30 - short_interest * 90 + revision * 70
        score = max(0, min(100, round(raw)))
        events = "; ".join(event["title"] for event in context.events[:2])
        evidence = [
            self.evidence("情绪分数", f"{sentiment:.2f}", "市场叙事越一致，价格越容易沿预期自我强化。", 0.62),
            self.evidence("20 日机构资金流", f"{flow * 100:.1f}%", "资金流是反身性是否继续的关键证据。", 0.64),
            self.evidence("空头比例", f"{short_interest * 100:.1f}%", "高空头会放大波动，也可能形成挤压。", 0.48),
            self.evidence("近期事件", events or "暂无显著事件", "事件决定叙事是否有继续发酵的燃料。", 0.52),
        ]
        risks = []
        if sentiment > 0.7 and flow < 0:
            risks.append(self.risk("叙事拥挤", 7, "情绪强但资金没有跟随，容易出现预期回撤。", "资金流重新转正"))
        if revision < -0.03:
            risks.append(self.risk("基本面打断叙事", 6, "盈利预期下修可能破坏市场叙事。", "盈利预期停止下修"))
        return AgentOpinion(
            agent=self.name,
            philosophy=self.philosophy,
            stance=self.stance_from_score(score),
            score=score,
            confidence=60,
            summary=f"反身性视角评分 {score}，重点观察叙事与资金是否同向。",
            evidence=evidence,
            risks=risks,
            watchlist=["机构资金流", "新闻催化", "盈利预期变化"],
        )

