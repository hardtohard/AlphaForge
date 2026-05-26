from __future__ import annotations

from abc import ABC, abstractmethod

from core.schema import AgentOpinion, Evidence, MarketContext, ResearchPlan, RiskItem


class BaseAgent(ABC):
    name = "BaseAgent"
    philosophy = "Evidence-first analysis"
    focus: list[str] = []

    @abstractmethod
    def analyze(self, context: MarketContext, plan: ResearchPlan) -> AgentOpinion:
        raise NotImplementedError

    def evidence(
        self,
        label: str,
        value: object,
        interpretation: str,
        weight: float = 0.5,
        source: str = "computed_market_context",
    ) -> Evidence:
        return Evidence(label=label, value=str(value), interpretation=interpretation, weight=weight, source=source)

    def risk(self, label: str, severity: int, explanation: str, monitor: str) -> RiskItem:
        return RiskItem(label=label, severity=severity, explanation=explanation, monitor=monitor)

    def stance_from_score(self, score: int) -> str:
        if score >= 72:
            return "积极"
        if score >= 58:
            return "谨慎看多"
        if score >= 44:
            return "中性"
        if score >= 30:
            return "谨慎"
        return "回避"
