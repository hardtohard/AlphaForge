from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import os

from core.llm import LocalLLM
from core.orchestration import ResearchOrchestrator
from core.planning import Planner
from core.schema import ResearchReport
from finance.market import MarketDataProvider
from finance.risk import risk_heatmap
from intelligence.graham import GrahamValueAgent
from intelligence.risk_committee import RiskCommitteeAgent
from intelligence.simons import SimonsFactorAgent
from intelligence.soros import SorosReflexivityAgent
from workflows.investment_research.reporting import build_report, influence_graph


class InvestmentResearchWorkflow:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.planner = Planner()
        self.market = MarketDataProvider(root)
        self.llm = LocalLLM()
        self.orchestrator = ResearchOrchestrator(
            agents=[
                GrahamValueAgent(),
                SimonsFactorAgent(),
                SorosReflexivityAgent(),
                RiskCommitteeAgent(),
            ]
        )

    def symbols(self):
        return self.market.symbols()

    def config(self) -> dict:
        return {
            "data_mode": os.environ.get("ALPHAFORGE_DATA_MODE", "live"),
            "llm": self.llm.status(timeout=1),
            "notes": [
                "真实行情优先使用 Yahoo Finance chart API。",
                "美股财报优先使用 SEC companyfacts。",
                "情绪、空头和机构资金流需要后续接入付费或授权数据源。",
            ],
        }

    def run(self, query: str, symbol: str | None = None, horizon: str = "未来半年") -> dict:
        plan = self.planner.plan(query=query, symbol=symbol, horizon=horizon)
        context = self.market.context(plan.symbol, plan.horizon)
        opinions, debate, decision = self.orchestrator.run(context, plan)
        markdown = build_report(context, plan, opinions, debate, decision)
        llm_status = self.llm.status(timeout=1)
        llm_review = None
        if os.environ.get("ALPHAFORGE_ENABLE_LLM", "0") == "1":
            llm_review = self._llm_review(markdown)
            if llm_review:
                markdown = f"{markdown}\n\n## 本地模型审稿\n{llm_review}\n"
        report = ResearchReport(
            plan=plan,
            context=context,
            opinions=opinions,
            debate=debate,
            decision=decision,
            markdown=markdown,
            influence_graph=influence_graph(context),
        )
        payload = report.to_dict()
        payload["risk_heatmap"] = risk_heatmap(context)
        payload["llm"] = llm_status
        payload["llm_review"] = llm_review
        return payload

    def audit(self, query: str, symbol: str | None = None, horizon: str = "未来半年") -> dict:
        plan = self.planner.plan(query=query, symbol=symbol, horizon=horizon)
        context = self.market.context(plan.symbol, plan.horizon)
        return {
            "plan": asdict(plan),
            "context": asdict(context),
            "audit": context.audit,
            "lineage": context.lineage,
            "warnings": context.warnings,
            "data_quality": context.data_quality,
        }

    def _llm_review(self, deterministic_report: str) -> str | None:
        prompt = f"""你是本地运行的投研审稿人。只能基于下方报告，不得引入外部事实。

请用中文输出：
1. 结论是否被证据支持
2. 最大数据缺口
3. 最值得继续验证的一件事

报告：
{deterministic_report}
"""
        return self.llm.generate(prompt, timeout=20)
