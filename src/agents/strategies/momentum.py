from __future__ import annotations

from typing import List

from src.agents.base import BaseAgent
from src.core.types import Candle, Position, Signal, SignalAction, Tick
from src.core.utils import atr, ema


class MomentumScalperAgent(BaseAgent):
    """Simple EMA crossover + momentum filter for micro-scalping.

    - BUY when fast EMA crosses above slow EMA and recent momentum is positive
    - SELL when fast EMA crosses below slow EMA and recent momentum is negative
    """

    def evaluate(self, candles: List[Candle], tick: Tick, positions: List[Position]) -> Signal:
        fast_n = int(self.params.get("fast_ema", 9))
        slow_n = int(self.params.get("slow_ema", 21))
        lookback = int(self.params.get("momentum_lookback", 5))
        min_atr_points = float(self.params.get("min_atr_points", 0))

        if len(candles) < max(slow_n + 2, lookback + 2):
            return self._hold("not enough candles")

        closes = [c.close for c in candles]
        highs = [c.high for c in candles]
        lows = [c.low for c in candles]

        fast_prev = ema(closes[:-1], fast_n)
        fast_now = ema(closes, fast_n)
        slow_prev = ema(closes[:-1], slow_n)
        slow_now = ema(closes, slow_n)

        if any(map(lambda x: x != x, [fast_prev, fast_now, slow_prev, slow_now])):  # NaN check
            return self._hold("indicator warmup")

        momentum = closes[-1] - closes[-(lookback + 1)]
        atr_val = atr(highs, lows, closes, period=14)
        # Normalize ATR to "points" roughly (works for XAU with point=0.01/0.1 depending on broker; conservative)
        atr_points = atr_val / 0.01 if atr_val == atr_val else 0.0

        meta = {
            "fast_prev": fast_prev,
            "fast_now": fast_now,
            "slow_prev": slow_prev,
            "slow_now": slow_now,
            "momentum": momentum,
            "atr": atr_val,
            "atr_points": atr_points,
        }

        if min_atr_points > 0 and atr_points < min_atr_points:
            return self._hold("atr too low", meta=meta)

        crossed_up = fast_prev <= slow_prev and fast_now > slow_now
        crossed_down = fast_prev >= slow_prev and fast_now < slow_now
        trend_up = fast_now > slow_now
        trend_down = fast_now < slow_now

        # Entry signals (prefer crosses, allow strong trend continuation)
        if crossed_up and momentum > 0:
            conf = min(0.95, 0.65 + abs(momentum) / max(abs(closes[-1]) * 0.001, 1e-9) * 0.05)
            return Signal(self.name, self.symbol, SignalAction.BUY, confidence=float(conf), reason="ema cross up + momentum", meta=meta)
        if crossed_down and momentum < 0:
            conf = min(0.95, 0.65 + abs(momentum) / max(abs(closes[-1]) * 0.001, 1e-9) * 0.05)
            return Signal(self.name, self.symbol, SignalAction.SELL, confidence=float(conf), reason="ema cross down + momentum", meta=meta)

        # Softer continuation signals
        if trend_up and momentum > 0 and (fast_now - slow_now) > (fast_prev - slow_prev):
            return Signal(self.name, self.symbol, SignalAction.BUY, confidence=0.56, reason="trend up continuation", meta=meta)
        if trend_down and momentum < 0 and (slow_now - fast_now) > (slow_prev - fast_prev):
            return Signal(self.name, self.symbol, SignalAction.SELL, confidence=0.56, reason="trend down continuation", meta=meta)

        return self._hold("no momentum setup", confidence=0.2, meta=meta)
