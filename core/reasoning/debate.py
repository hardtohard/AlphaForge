from __future__ import annotations

from core.schema import AgentOpinion, DebateResult, InvestmentDecision, MarketContext, ResearchPlan


class DebateSynthesizer:
    weights = {
        "Graham Value Agent": 0.26,
        "Simons Factor Agent": 0.28,
        "Soros Reflexivity Agent": 0.20,
        "Risk Committee Agent": 0.26,
    }

    def synthesize(
        self, context: MarketContext, plan: ResearchPlan, opinions: list[AgentOpinion]
    ) -> tuple[DebateResult, InvestmentDecision]:
        weighted = 0.0
        total_weight = 0.0
        for opinion in opinions:
            weight = self.weights.get(opinion.agent, 0.2)
            weighted += opinion.score * weight
            total_weight += weight
        consensus_score = round(weighted / max(total_weight, 0.1))

        risk_penalty = max((risk.severity for op in opinions for risk in op.risks), default=0)
        confidence = max(35, min(86, round(consensus_score - risk_penalty * 2 + 18)))
        label = self._label(consensus_score, risk_penalty)
        action = self._action(label)

        bull_case = [
            ev.interpretation
            for op in opinions
            for ev in op.evidence
            if ev.weight >= 0.62 and op.score >= 55
        ][:5]
        bear_case = [
            risk.explanation
            for op in opinions
            for risk in op.risks
            if risk.severity >= 6
        ][:5]
        conflicts = self._conflicts(opinions)
        reasoning_chain = self._reasoning_chain(plan, opinions, consensus_score, label)

        debate = DebateResult(
            consensus_score=consensus_score,
            consensus_label=label,
            conflicts=conflicts,
            bull_case=bull_case or ["没有足够强的正向证据，保持观察。"],
            bear_case=bear_case or ["主要风险暂未触发，但需要持续监控。"],
            reasoning_chain=reasoning_chain,
        )

        decision = InvestmentDecision(
            label=label,
            confidence=confidence,
            action=action,
            thesis=self._thesis(context, label, bull_case, bear_case),
            invalidation=self._invalidation(context),
            risk_budget=self._risk_budget(label, risk_penalty),
        )
        return debate, decision

    def _label(self, score: int, risk_penalty: int) -> str:
        adjusted = score - risk_penalty
        if adjusted >= 68:
            return "观察买入"
        if adjusted >= 56:
            return "中性偏多"
        if adjusted >= 45:
            return "中性观察"
        if adjusted >= 34:
            return "降低权重"
        return "回避"

    def _action(self, label: str) -> str:
        actions = {
            "观察买入": "允许小仓位试探，等待关键确认后再提升风险预算。",
            "中性偏多": "保留在重点观察池，只有在风险指标改善时加大投入。",
            "中性观察": "暂不主动进攻，等待价格、估值或事件出现更清晰信号。",
            "降低权重": "降低主动风险，优先保护本金和等待再评估。",
            "回避": "不进入交易候选，除非核心风险解除。",
        }
        return actions[label]

    def _conflicts(self, opinions: list[AgentOpinion]) -> list[str]:
        high = [op.agent for op in opinions if op.score >= 62]
        low = [op.agent for op in opinions if op.score <= 45]
        if high and low:
            return [f"{', '.join(high)} 给出正向判断，但 {', '.join(low)} 明确压低结论。"]
        return ["多 Agent 观点没有严重冲突，主要分歧来自风险预算大小。"]

    def _reasoning_chain(
        self, plan: ResearchPlan, opinions: list[AgentOpinion], score: int, label: str
    ) -> list[dict[str, str]]:
        chain = [
            {
                "step": task["id"],
                "owner": task["owner"],
                "finding": task["title"],
            }
            for task in plan.tasks[:1]
        ]
        for op in opinions:
            chain.append(
                {
                    "step": op.agent,
                    "owner": op.agent,
                    "finding": f"{op.stance}，评分 {op.score}，置信度 {op.confidence}。",
                }
            )
        chain.append(
            {
                "step": "investment_committee",
                "owner": "Orchestrator",
                "finding": f"综合评分 {score}，形成结论：{label}。",
            }
        )
        return chain

    def _thesis(self, context: MarketContext, label: str, bull_case: list[str], bear_case: list[str]) -> str:
        leading = bull_case[0] if bull_case else "正向证据不足"
        opposing = bear_case[0] if bear_case else "风险暂未明显失控"
        return f"{context.symbol} 当前结论为 {label}。核心支持来自：{leading}；主要约束来自：{opposing}。"

    def _invalidation(self, context: MarketContext) -> str:
        drawdown = abs(context.metric("max_drawdown_6m")) * 100
        return f"若价格跌破 200 日趋势、盈利预期继续下修，或 6 个月回撤扩大超过 {drawdown + 6:.1f}%，结论需要降级。"

    def _risk_budget(self, label: str, risk_penalty: int) -> str:
        if label in {"观察买入", "中性偏多"} and risk_penalty < 7:
            return "建议风险预算：低到中等，单一标的风险贡献不超过组合的 8%。"
        if label == "中性观察":
            return "建议风险预算：低，先观察确认信号，不急于提高仓位。"
        return "建议风险预算：极低，优先等待风险解除。"

