from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, List

import numpy as np


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def sma(values: Iterable[float], period: int) -> float:
    arr = list(values)
    if len(arr) < period or period <= 0:
        return float("nan")
    return float(np.mean(arr[-period:]))


def ema(values: List[float], period: int) -> float:
    if len(values) < period or period <= 0:
        return float("nan")
    k = 2 / (period + 1)
    e = float(np.mean(values[:period]))
    for v in values[period:]:
        e = v * k + e * (1 - k)
    return float(e)


def rsi(values: List[float], period: int = 14) -> float:
    if len(values) < period + 1:
        return float("nan")
    deltas = np.diff(np.array(values[-(period + 1) :], dtype=float))
    gains = np.where(deltas > 0, deltas, 0.0)
    losses = np.where(deltas < 0, -deltas, 0.0)
    avg_gain = float(np.mean(gains))
    avg_loss = float(np.mean(losses))
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


def atr(highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> float:
    if len(closes) < period + 1:
        return float("nan")
    trs = []
    for i in range(1, len(closes)):
        tr = max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1]))
        trs.append(tr)
    if len(trs) < period:
        return float("nan")
    return float(np.mean(trs[-period:]))


def bollinger(values: List[float], period: int = 20, std_mult: float = 2.0):
    if len(values) < period:
        return float("nan"), float("nan"), float("nan")
    window = np.array(values[-period:], dtype=float)
    mid = float(np.mean(window))
    std = float(np.std(window))
    upper = mid + std_mult * std
    lower = mid - std_mult * std
    return lower, mid, upper
