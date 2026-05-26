from __future__ import annotations

from core.agents import BaseAgent
from core.reasoning import DebateSynthesizer
from core.schema import AgentOpinion, MarketContext, ResearchPlan


class ResearchOrchestrator:
    def __init__(self, agents: list[BaseAgent]) -> None:
        self.agents = agents
        self.debate = DebateSynthesizer()

    def run(self, context: MarketContext, plan: ResearchPlan):
        opinions: list[AgentOpinion] = [agent.analyze(context, plan) for agent in self.agents]
        debate, decision = self.debate.synthesize(context, plan, opinions)
        return opinions, debate, decision

