from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field


class AppConfig(BaseModel):
    name: str = "TradingIA"
    mode: str = "paper"
    log_level: str = "INFO"
    loop_interval_seconds: float = 2.0
    timezone: str = "UTC"


class MT5Config(BaseModel):
    mode: str = "direct"  # direct | bridge
    login: int = 0
    password: str = ""
    server: str = ""
    terminal_path: str = ""
    bridge_host: str = "127.0.0.1"
    bridge_port: int = 8787
    bridge_token: str = "change-me"
    magic: int = 20241209
    deviation: int = 20


class TradingConfig(BaseModel):
    enabled: bool = False
    dry_run: bool = True
    symbols: List[str] = Field(default_factory=lambda: ["XAUUSDm"])
    timeframe: str = "M1"
    max_open_positions_total: int = 3
    max_open_positions_per_symbol: int = 1
    cooldown_seconds_per_symbol: int = 60


class RiskConfig(BaseModel):
    max_risk_per_trade_pct: float = 0.25
    max_daily_loss_pct: float = 2.0
    max_daily_trades: int = 30
    max_spread_points: float = 50.0
    min_equity_usd: float = 10.0
    default_sl_points: float = 200.0
    default_tp_points: float = 200.0
    max_lot: float = 0.05
    min_lot: float = 0.01
    lot_step: float = 0.01


class AgentDef(BaseModel):
    name: str
    kind: str
    symbol: str
    timeframe: str = "M1"
    params: Dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True


class OrchestratorConfig(BaseModel):
    consensus_mode: str = "risk_veto"  # risk_veto | majority | unanimous
    min_confidence: float = 0.55


class AgentsConfig(BaseModel):
    orchestrator: OrchestratorConfig = Field(default_factory=OrchestratorConfig)
    enabled: List[AgentDef] = Field(default_factory=list)


class StorageConfig(BaseModel):
    journal_path: str = "data/trade_journal.sqlite"
    write_csv: bool = True
    csv_path: str = "data/trade_journal.csv"


class Settings(BaseModel):
    app: AppConfig = Field(default_factory=AppConfig)
    mt5: MT5Config = Field(default_factory=MT5Config)
    trading: TradingConfig = Field(default_factory=TradingConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    agents: AgentsConfig = Field(default_factory=AgentsConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_settings(config_path: str | Path = "config/settings.yaml") -> Settings:
    load_dotenv(override=False)
    path = Path(config_path)
    data: Dict[str, Any] = {}
    if path.exists():
        with path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

    # Environment overrides (convenient for secrets)
    env_overrides: Dict[str, Any] = {"mt5": {}}
    if os.getenv("MT5_LOGIN"):
        env_overrides["mt5"]["login"] = int(os.getenv("MT5_LOGIN", "0"))
    if os.getenv("MT5_PASSWORD"):
        env_overrides["mt5"]["password"] = os.getenv("MT5_PASSWORD", "")
    if os.getenv("MT5_SERVER"):
        env_overrides["mt5"]["server"] = os.getenv("MT5_SERVER", "")
    if os.getenv("MT5_TERMINAL_PATH"):
        env_overrides["mt5"]["terminal_path"] = os.getenv("MT5_TERMINAL_PATH", "")
    if os.getenv("MT5_BRIDGE_HOST"):
        env_overrides["mt5"]["bridge_host"] = os.getenv("MT5_BRIDGE_HOST", "")
    if os.getenv("MT5_BRIDGE_PORT"):
        env_overrides["mt5"]["bridge_port"] = int(os.getenv("MT5_BRIDGE_PORT", "8787"))
    if os.getenv("MT5_BRIDGE_TOKEN"):
        env_overrides["mt5"]["bridge_token"] = os.getenv("MT5_BRIDGE_TOKEN", "")

    merged = _deep_merge(data, env_overrides)
    return Settings.model_validate(merged)
