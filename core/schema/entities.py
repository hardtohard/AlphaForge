from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Evidence:
    label: str
    value: str
    interpretation: str
    weight: float = 0.5
    source: str = "demo_snapshot"


@dataclass
class RiskItem:
    label: str
    severity: int
    explanation: str
    monitor: str


@dataclass
class MarketContext:
    symbol: str
    name: str
    sector: str
    as_of: str
    price: float
    horizon: str
    metrics: dict[str, float]
    events: list[dict[str, str]]
    source: str
    lineage: list[dict[str, str]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    data_quality: int = 0
    audit: dict[str, Any] = field(default_factory=dict)

    def metric(self, key: str, default: float = 0.0) -> float:
        value = self.metrics.get(key, default)
        return float(value) if value is not None else default


@dataclass
class ResearchPlan:
    query: str
    symbol: str
    horizon: str
    tasks: list[dict[str, str]]


@dataclass
class AgentOpinion:
    agent: str
    philosophy: str
    stance: str
    score: int
    confidence: int
    summary: str
    evidence: list[Evidence] = field(default_factory=list)
    risks: list[RiskItem] = field(default_factory=list)
    watchlist: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DebateResult:
    consensus_score: int
    consensus_label: str
    conflicts: list[str]
    bull_case: list[str]
    bear_case: list[str]
    reasoning_chain: list[dict[str, str]]


@dataclass
class InvestmentDecision:
    label: str
    confidence: int
    action: str
    thesis: str
    invalidation: str
    risk_budget: str


@dataclass
class ResearchReport:
    plan: ResearchPlan
    context: MarketContext
    opinions: list[AgentOpinion]
    debate: DebateResult
    decision: InvestmentDecision
    markdown: str
    influence_graph: list[dict[str, str]]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
