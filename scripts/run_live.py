#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agents.factory import build_agents
from src.agents.orchestrator import Orchestrator
from src.core.config import load_settings
from src.core.logging import setup_logging
from src.mt5.bridge_client import MT5BridgeClient
from src.mt5.direct_client import MT5DirectClient
from src.risk.manager import RiskManager
from src.storage.journal import TradeJournal


def build_client(settings):
    mode = settings.mt5.mode.lower().strip()
    if mode == "direct":
        return MT5DirectClient(
            login=settings.mt5.login,
            password=settings.mt5.password,
            server=settings.mt5.server,
            terminal_path=settings.mt5.terminal_path,
        )
    if mode == "bridge":
        return MT5BridgeClient(
            host=settings.mt5.bridge_host,
            port=settings.mt5.bridge_port,
            token=settings.mt5.bridge_token,
        )
    raise ValueError(f"Unknown mt5.mode: {settings.mt5.mode} (use 'direct' or 'bridge')")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run TradingIA live against MetaTrader 5.")
    parser.add_argument("--config", default="config/settings.yaml", help="Path to config YAML")
    parser.add_argument("--dry-run", action="store_true", help="Force dry-run (no orders sent)")
    parser.add_argument("--iterations", type=int, default=0, help="Number of cycles (0 = infinite)")
    parser.add_argument("--interval", type=float, default=None, help="Seconds between cycles")
    args = parser.parse_args()

    settings = load_settings(args.config)
    setup_logging(settings.app.log_level)

    if args.dry_run:
        settings.trading.dry_run = True
        settings.trading.enabled = False

    # Safety banner
    print("=" * 70)
    print("TradingIA LIVE RUNNER")
    print(f"  mt5.mode         = {settings.mt5.mode}")
    print(f"  trading.enabled  = {settings.trading.enabled}")
    print(f"  trading.dry_run  = {settings.trading.dry_run}")
    print(f"  symbols          = {settings.trading.symbols}")
    print(f"  max_risk/trade   = {settings.risk.max_risk_per_trade_pct}%")
    print(f"  max_daily_loss   = {settings.risk.max_daily_loss_pct}%")
    print("=" * 70)
    if settings.trading.enabled and not settings.trading.dry_run:
        confirm = os.getenv("TRADINGIA_CONFIRM", "")
        if confirm != "I_UNDERSTAND_THE_RISK":
            raise SystemExit(
                "Refusing to run with real orders. Set TRADINGIA_CONFIRM=I_UNDERSTAND_THE_RISK or use --dry-run."
            )
        print("WARNING: REAL ORDERS ARE ENABLED. Starting in 5 seconds... (Ctrl+C to abort)")
        time.sleep(5)

    client = build_client(settings)
    client.connect()

    agents = build_agents(settings)
    if not agents:
        raise SystemExit("No agents configured. Check config/settings.yaml")

    journal = TradeJournal(
        db_path=settings.storage.journal_path,
        csv_path=settings.storage.csv_path,
        write_csv=settings.storage.write_csv,
    )
    risk = RiskManager(risk=settings.risk, trading=settings.trading)
    orch = Orchestrator(settings=settings, client=client, agents=agents, risk=risk, journal=journal)

    interval = args.interval if args.interval is not None else settings.app.loop_interval_seconds
    print(f"Connected. Running {len(agents)} agent(s), interval={interval}s")
    print("Agents:", ", ".join(f"{a.name}[{a.symbol}]" for a in agents))

    i = 0
    try:
        while True:
            i += 1
            summary = orch.run_once()
            acct = client.account_info()
            npos = len(client.positions())
            print(f"[cycle {i}] equity={acct.equity:.2f} balance={acct.balance:.2f} positions={npos} signals={len(summary.get('signals', []))}")
            if args.iterations and i >= args.iterations:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped by user.")
    finally:
        try:
            client.shutdown()
        except Exception:
            pass
        print("Disconnected.")


if __name__ == "__main__":
    main()
