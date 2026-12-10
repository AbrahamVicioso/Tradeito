# Tradeito (TradingIA) - Multi-Agent MT5 Micro-Trading Environment

Ambiente para operar micro-operaciones en Exness a través de MetaTrader 5 usando múltiples agentes de IA.

## Estructura

```
tradingia/
├── config/                 # Configuración (cuentas, símbolos, riesgo)
├── src/
│   ├── core/               # Tipos, eventos, utilidades
│   ├── mt5/                # Conexión y ejecución en MT5
│   ├── agents/             # Orquestador y agentes de trading
│   │   └── strategies/     # Estrategias (scalping, momentum, etc.)
│   ├── risk/               # Gestión de riesgo y límites
│   └── storage/            # Persistencia (journal/SQLite)
├── scripts/                # Scripts de ejecución
├── data/                   # Datos locales / DB
└── logs/                   # Logs de ejecución
```

## Requisitos

- Python 3.11+ (recomendado)
- MetaTrader 5 instalado (Windows o bajo Wine en Linux)
- Cuenta Exness (demo o real) habilitada para trading algorítmico

### Nota sobre Linux + Wine

El paquete oficial `MetaTrader5` de Python es para Windows. En Linux hay dos opciones:

1. **Wine + Python de Windows (recomendado para este proyecto)**
   - Instalar Python para Windows dentro de Wine
   - Instalar `MetaTrader5` dentro de ese Python
   - Ejecutar el bot con el Python de Wine

2. **Puente (bridge)**
   - Correr un pequeño servidor en el lado Windows/Wine que exponga la API MT5
   - El orquestador en Linux se conecta por TCP

Este proyecto incluye un `MT5Bridge` (TCP) y un conector directo (`MT5DirectClient`) para que puedas elegir.

## Instalación rápida (Linux nativo, para desarrollo/orquestación)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp config/settings.example.yaml config/settings.yaml
cp .env.example .env
```

## Configuración

Edita `config/settings.yaml` y `.env`:

- Credenciales MT5 (login, password, server)
- Símbolos a operar (ej. `XAUUSDm`, `EURUSDm` en Exness)
- Límites de riesgo (riesgo por operación, pérdida diaria máxima, etc.)
- Agentes habilitados y sus parámetros

## Ejecución

Simulación (sin enviar órdenes reales, usa datos mock):
```bash
.venv/bin/python scripts/run_sim.py
```

En vivo (requiere MT5 conectado):
```bash
.venv/bin/python scripts/run_live.py
```

Dry-run en vivo (lee mercado real pero NO envía órdenes):
```bash
.venv/bin/python scripts/run_live.py --dry-run
```

## Seguridad

- Empieza en **cuenta DEMO**.
- Mantén `trading.enabled: false` hasta validar.
- Los límites de riesgo son obligatorios: el `RiskManager` bloquea órdenes que los violen.
- Micro-operaciones: usa lotajes mínimos y stops definidos.

## Disclaimer

Este software es para fines educativos/experimentales. Operar CFDs/FX conlleva alto riesgo de pérdida. Úsalo bajo tu propia responsabilidad.


## Aprendizaje continuo (autónomo)

- `docs/LEARNING_LOG.md`: bitácora de operaciones, resultados y lecciones.
- `docs/skills/`: skills operativas (estudio de mercado, riesgo micro, revisión post-trade).
- `scripts/scan_market.py`: escáner multi-símbolo (solo lectura) para detectar sesgo BUY/SELL.

Flujo recomendado: **escanear -> estudiar -> operar micro -> registrar -> revisar -> ajustar reglas**.
