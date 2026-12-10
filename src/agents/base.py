from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from src.core.types import Candle, Position, Signal, Tick


class BaseAgent(ABC):
    def __init__(self, name: str, symbol: str, timeframe: str, params: dict | None = None):
        self.name = name
        self.symbol = symbol
        self.timeframe = timeframe
        self.params = params or {}

    @abstractmethod
    def evaluate(self, candles: List[Candle], tick: Tick, positions: List[Position]) -> Signal:
        """Return a trading signal based on current market state."""
        raise NotImplementedError

    def _hold(self, reason: str = "no setup", confidence: float = 0.0, meta: Optional[dict] = None) -> Signal:
        from src.core.types import SignalAction

        return Signal(
            agent=self.name,
            symbol=self.symbol,
            action=SignalAction.HOLD,
            confidence=confidence,
            reason=reason,
            meta=meta or {},
        )
