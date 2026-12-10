from __future__ import annotations

from typing import List

from src.agents.base import BaseAgent
from src.core.types import Candle, Position, Signal, SignalAction, Tick
from src.core.utils import bollinger, rsi


class MeanReversionScalperAgent(BaseAgent):
    """RSI + Bollinger mean-reversion scalper.

    - BUY when RSI is oversold and price is near/below lower band
    - SELL when RSI is overbought and price is near/above upper band
    """

    def evaluate(self, candles: List[Candle], tick: Tick, positions: List[Position]) -> Signal:
        rsi_period = int(self.params.get("rsi_period", 14))
        rsi_buy_below = float(self.params.get("rsi_buy_below", 30))
        rsi_sell_above = float(self.params.get("rsi_sell_above", 70))
        bb_period = int(self.params.get("bollinger_period", 20))
        bb_std = float(self.params.get("bollinger_std", 2.0))

        if len(candles) < max(rsi_period + 2, bb_period + 1):
            return self._hold("not enough candles")

        closes = [c.close for c in candles]
        price = closes[-1]
        rsi_val = rsi(closes, rsi_period)
        lower, mid, upper = bollinger(closes, bb_period, bb_std)

        meta = {"rsi": rsi_val, "bb_lower": lower, "bb_mid": mid, "bb_upper": upper, "price": price}

        if any(x != x for x in [rsi_val, lower, mid, upper]):
            return self._hold("indicator warmup")

        # Distance to bands as confidence hint
        band_width = max(upper - lower, 1e-9)

        if rsi_val <= rsi_buy_below and price <= lower + band_width * 0.15:
            conf = min(0.95, 0.6 + (rsi_buy_below - rsi_val) / max(rsi_buy_below, 1) * 0.3)
            return Signal(self.name, self.symbol, SignalAction.BUY, confidence=float(conf), reason="oversold near lower band", meta=meta)

        if rsi_val >= rsi_sell_above and price >= upper - band_width * 0.15:
            conf = min(0.95, 0.6 + (rsi_val - rsi_sell_above) / max(100 - rsi_sell_above, 1) * 0.3)
            return Signal(self.name, self.symbol, SignalAction.SELL, confidence=float(conf), reason="overbought near upper band", meta=meta)

        # Mild mean-revert bias (lower confidence)
        if rsi_val < 40 and price < mid:
            return Signal(self.name, self.symbol, SignalAction.BUY, confidence=0.52, reason="mild oversold bias", meta=meta)
        if rsi_val > 60 and price > mid:
            return Signal(self.name, self.symbol, SignalAction.SELL, confidence=0.52, reason="mild overbought bias", meta=meta)

        return self._hold("no mean-reversion setup", confidence=0.2, meta=meta)
