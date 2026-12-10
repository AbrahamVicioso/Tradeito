from __future__ import annotations

from typing import List

from src.agents.base import BaseAgent
from src.agents.strategies.mean_reversion import MeanReversionScalperAgent
from src.agents.strategies.momentum import MomentumScalperAgent
from src.core.config import Settings


def build_agents(settings: Settings) -> List[BaseAgent]:
    agents: List[BaseAgent] = []
    for a in settings.agents.enabled:
        if not a.enabled:
            continue
        kind = a.kind.lower().strip()
        if kind == "momentum":
            agents.append(MomentumScalperAgent(name=a.name, symbol=a.symbol, timeframe=a.timeframe, params=a.params))
        elif kind in ("mean_reversion", "meanreversion", "reversion"):
            agents.append(MeanReversionScalperAgent(name=a.name, symbol=a.symbol, timeframe=a.timeframe, params=a.params))
        else:
            raise ValueError(f"Unknown agent kind: {a.kind} (agent {a.name})")
    return agents
