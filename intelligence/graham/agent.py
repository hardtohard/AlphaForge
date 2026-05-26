from __future__ import annotations

from core.agents import BaseAgent
from core.schema import AgentOpinion, MarketContext, ResearchPlan
from finance.valuation import quality_score, valuation_score


class GrahamValueAgent(BaseAgent):
    name = "Graham Value Agent"
    philosophy = "安全边际、现金流和估值纪律"
    focus = ["PE", "PS", "现金流", "负债", "安全边际"]

    def analyze(self, context: MarketContext, plan: ResearchPlan) -> AgentOpinion:
        value = valuation_score(context)
        quality = quality_score(context)
        score = round(value * 0.62 + quality * 0.38)
        evidence = [
            self.evidence("PE 估算", f"{context.metric('pe_fwd'):.1f}", "当前版本优先用 SEC 年报净利润和最新价格估算，缺失时会降权。", 0.56),
            self.evidence("收入增速", f"{context.metric('revenue_growth_yoy') * 100:.1f}%", "增长可部分解释高估值，但不能替代现金回报。", 0.62),
            self.evidence("自由现金流率", f"{context.metric('free_cash_flow_margin') * 100:.1f}%", "现金流质量越高，抗冲击能力越强。", 0.64),
            self.evidence("负债权益比", f"{context.metric('debt_to_equity'):.2f}", "低杠杆提高周期下行时的生存能力。", 0.58),
        ]
        risks = []
        if value < 45:
            risks.append(self.risk("安全边际不足", 7, "估值相对增长和现金流偏贵，容错率有限。", "估值分位或盈利预期改善"))
        if quality < 45:
            risks.append(self.risk("质量折价", 6, "现金流、利润率或盈利修正不足以支撑高预期。", "自由现金流率和盈利修正"))
        return AgentOpinion(
            agent=self.name,
            philosophy=self.philosophy,
            stance=self.stance_from_score(score),
            score=score,
            confidence=62 if abs(value - quality) < 22 else 54,
            summary=f"价值视角评分 {score}。重点判断是当前价格是否提供足够安全边际。",
            evidence=evidence,
            risks=risks,
            watchlist=["估值分位", "自由现金流率", "盈利预期修正"],
        )
