from __future__ import annotations

from core.agents import BaseAgent
from core.schema import AgentOpinion, MarketContext, ResearchPlan
from finance.factors import factor_score, momentum_label


class SimonsFactorAgent(BaseAgent):
    name = "Simons Factor Agent"
    philosophy = "统计证据、因子稳定性和可重复性"
    focus = ["动量", "均线距离", "成交量异常", "波动率", "回撤"]

    def analyze(self, context: MarketContext, plan: ResearchPlan) -> AgentOpinion:
        score = factor_score(context)
        label = momentum_label(context)
        evidence = [
            self.evidence("3 个月收益", f"{context.metric('return_3m') * 100:.1f}%", f"中期动量状态：{label}。", 0.68),
            self.evidence("50 日均线距离", f"{context.metric('ma50_distance') * 100:.1f}%", "价格相对中期趋势的位置影响胜率。", 0.66),
            self.evidence("成交量 Z 分数", f"{context.metric('volume_zscore'):.2f}", "成交量异常可提示资金行为变化。", 0.54),
            self.evidence("30 日波动率", f"{context.metric('volatility_30d') * 100:.1f}%", "波动率越高，信号需要更严格过滤。", 0.58),
        ]
        risks = []
        if context.metric("volatility_30d") > 0.42:
            risks.append(self.risk("信号噪音上升", 7, "波动率过高会降低动量信号的稳定性。", "波动率回落且趋势仍在"))
        if context.metric("ma50_distance") < 0:
            risks.append(self.risk("趋势未确认", 6, "价格低于 50 日均线，统计胜率需要降权。", "重新站上 50 日均线"))
        return AgentOpinion(
            agent=self.name,
            philosophy=self.philosophy,
            stance=self.stance_from_score(score),
            score=score,
            confidence=66 if score > 50 else 58,
            summary=f"因子视角显示 {label}，量价结构评分 {score}。",
            evidence=evidence,
            risks=risks,
            watchlist=["50 日均线", "成交量 Z 分数", "30 日波动率"],
        )

