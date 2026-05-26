from __future__ import annotations

from core.schema import ResearchPlan


class Planner:
    aliases = {
        "特斯拉": "TSLA",
        "tesla": "TSLA",
        "tsla": "TSLA",
        "英伟达": "NVDA",
        "nvidia": "NVDA",
        "nvda": "NVDA",
        "苹果": "AAPL",
        "apple": "AAPL",
        "aapl": "AAPL",
        "标普": "SPY",
        "spy": "SPY",
    }

    def plan(self, query: str, symbol: str | None = None, horizon: str = "未来半年") -> ResearchPlan:
        resolved = self.resolve_symbol(query, symbol)
        tasks = [
            {"id": "market_context", "owner": "Data Layer", "title": "构建市场上下文"},
            {"id": "value_review", "owner": "GrahamAgent", "title": "估值与安全边际审查"},
            {"id": "factor_review", "owner": "SimonsAgent", "title": "动量、波动和统计特征审查"},
            {"id": "reflexivity_review", "owner": "SorosAgent", "title": "情绪、资金与反身性审查"},
            {"id": "risk_challenge", "owner": "RiskCommitteeAgent", "title": "风险、反方观点和失效条件"},
            {"id": "decision", "owner": "Orchestrator", "title": "融合结论并生成研究报告"},
        ]
        return ResearchPlan(query=query, symbol=resolved, horizon=horizon, tasks=tasks)

    def resolve_symbol(self, query: str, symbol: str | None) -> str:
        if symbol:
            return symbol.upper()
        lowered = query.lower()
        for key, value in self.aliases.items():
            if key in lowered:
                return value
        return "TSLA"

