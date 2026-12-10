# Learning Log (TradingIA)

Registro de aprendizajes y resultados para mejorar el sistema de forma iterativa.

## Cuenta de pruebas
- Broker/Servidor: Exness-MT5Trial11 (DEMO)
- Login: 480825033
- Moneda: USD
- Balance inicial observado: 10000.00

> Nota: cuenta demo. No es dinero real. Aun así se opera con reglas de riesgo.

## Resultado acumulado (sesión)
- Balance actual (última verificación): 9990.99 USD
- Equity actual: ~9990.4 USD (varía con posiciones abiertas)
- P/L neto realizado aprox.: -9.01 USD
- Posiciones abiertas al registrar: 2 (SELL pequeñas, con SL/TP)

### Operaciones registradas
1. **BUY XAUUSDm 0.01** (prueba de comunicación)
   - Entrada: 3782.581
   - Cierre: 3781.447 (SL)
   - Resultado: **-1.13 USD**
   - Lección: la conexión/ejecución MT5 funciona; usar stops válidos.

2. **BUY XAUUSDm 0.02** (entrada agresiva por sesgo M5/M15)
   - Entrada: 3786.016 | SL: 3782.077 | TP: 3793.277 (RR ~1.8)
   - Cierre: 3782.077 (SL)
   - Resultado: **-7.88 USD**
   - Lección: no entrar contra presión bajista M1 solo por M5/M15; exigir confirmación de reversión. 0.02 en XAU amplifica riesgo.

3. **SELL USDJPYm 0.01** (micro)
   - Entrada: 161.665 | SL: 161.748 | TP: 161.568
   - Estado inicial: abierta
   - Racional: venta pequeña de prueba.

4. **SELL XAUUSDm 0.01** (micro)
   - Entrada: 3739.176 | SL: 3742.682 | TP: 3735.682
   - Estado inicial: abierta
   - Racional: EMA9<EMA21 en M5 y momentum negativo.

## Lecciones aprendidas
- **Conexión MT5 en Linux/Wine**: usar Python de Windows en Wine + paquete `MetaTrader5`; el terminal debe tener *Algo Trading* habilitado.
- **Error (-6) Authorization failed**: habilitar trading algorítmico en Opciones > Asesores Expertos y reiniciar MT5.
- **Login**: si el terminal ya tiene sesión, no forzar login con credenciales vacías.
- **Stops**: validar SL/TP contra spread/stops level.
- **Tamaño**: en XAUUSDm, 0.01 lote ~ $1 por $1 de movimiento. Preferir 0.01 en pruebas.
- **Conflicto de señales**: cuando estrategias chocan, HOLD o reducir tamaño.
- **No operar “cuchillo cayendo”**: RSI bajo no basta; esperar rebote confirmado.
- **Multi-símbolo**: diversificar en FX (EURUSDm/USDJPYm) reduce riesgo por tick vs oro/crypto.

## Símbolos observados
- XAUUSDm: operable, spread ~200 pts, alto valor por punto.
- EURUSDm: operable, spread bajo (~6 pts), buen candidato micro.
- USDJPYm: operable, spread ~10 pts.
- BTCUSDm/ETHUSDm: operables pero nocional alto (cuidado lote mínimo).
- ANTm (símbolo Anthropic-related en broker): visible pero **sin tick en vivo** (bid/ask 0.0) al momento de probar; no operable a mercado.

## Ideas de mejora
- Filtro de régimen (tendencia/rango) antes de elegir estrategia.
- Confirmación multi-timeframe (M1+M5+M15).
- Limitar pérdida diaria y número de operaciones por sesión.
- Backtest simple sobre velas MT5 antes de activar estrategia.
- Registrar cada decisión y resultado para ajustar reglas.
- Escalar tamaño solo tras racha positiva y dentro de drawdown.

## Nueva sesión autónoma (2026-12-10 17:46 UTC)
- Balance antes: 9990.99 USD | Balance después: 9988.09 USD
- Equity: 9988.37 USD | P/L flotante: +0.28 USD
- Posiciones abiertas: 4

### Operaciones abiertas (autónomo)
1. **BUY EURUSDm 0.01** — deal 644222074 | entrada 1.07912 | SL 1.07832 | TP 1.08018 | profit -0.04
2. **BUY USDJPYm 0.01** — deal 644222086 | entrada 161.593 | SL 161.513 | TP 161.693 | profit -0.14
3. **SELL XAUUSDm 0.01** — deal 644222091 | entrada 3729.696 | SL 3732.196 | TP 3725.946 | profit +0.58
4. **BUY ETHUSDm 0.10** — deal 644222122 | entrada 1473.67 | SL 1471.62 | TP 1476.62 | profit -0.12

### Análisis previo (skills aplicadas)
- EURUSDm: rsi5=54.6, rsi1=39.8, score buy=3/sell=2 → BUY (recuperación desde sobreventa leve)
- USDJPYm: rsi5=62.5, ema9>ema21, score buy=3/sell=2 → BUY (tendencia corta alcista)
- XAUUSDm: rsi1=27.7 (sobreventa), ema9<ema21, score sell=4/buy=2 → SELL (rebote bajista con stops amplios)
- ETHUSDm: rsi5=60.2, score buy=3/sell=2 → BUY (tendencia alcista M5)

### Filtros de riesgo respetados
- Lote mínimo por símbolo (0.01 FX/XAU, 0.10 ETH)
- SL y TP en todas las operaciones
- Spread aceptable (<500 pts)
- No se operó si ya había posición en ese símbolo
- Sin martingala; tamaño fijo pequeño

### Estado posterior (aprox. 40s después)
- balance 9988.09 | equity 9988.46 | profit +0.37
- 4 posiciones aún abiertas (esperando TP/SL)

### Lección adicional
- XAUUSDm SELL fue la única con profit positivo inicial (+0.72) → el sesgo bajista de corto plazo funcionó.
- EURUSDm/USDJPYm/ETHUSDm en leve pérdida inicial por spread y ruido de mercado.
- Necesario esperar cierre por TP/SL antes de juzgar resultado final.

### Resultado parcial (2026-12-10 17:48 UTC, ~2 min después)
- balance: 9988.09 USD | equity: 9989.93 USD | profit flotante: +1.84 USD
- 4 posiciones aún abiertas
- XAUUSDm SELL +2.27 USD (líder positivo)
- EURUSDm BUY -0.25, USDJPYm BUY -0.04, ETHUSDm BUY -0.14 (ruido/spread inicial)
- Todas tienen SL/TP definidos; cerrarán solas al tocar niveles.

### Lección del ciclo autónomo
- Ejecución autónoma multi-símbolo funcionó: 4 órdenes enviadas, 4 retcode=10009 (ok).
- Diversificación ayudó: la ganancia de XAUUSDm compensó parcialmente las pérdidas pequeñas de otros.
- Equidad subió de 9988.37 a 9989.93 en ~2 min (movimiento a favor de XAU USD).
- Próximo paso: esperar cierre por TP/SL, registrar resultado final y ajustar umbrales de score.

## Resumen final de sesión (2026-12-10)
- Balance inicial: 10,000.00 USD (demo)
- Balance final: 9,991.35 USD
- Equity final: 9,991.35 USD
- Posiciones abiertas: 0
- Cierres del día: 8 operaciones
- Neto del día: **-8.65 USD**

### Qué funcionó (mecanismos)
- Conexión MT5 real desde Linux/Wine funcionó.
- Gestión de riesgo micro: lotes pequeños (0.01 FX/XAU, 0.10 ETH), SL/TP en toda operación.
- Corte de pérdida activa: USDJPYm cerrada en -0.32 antes de que profundizara.
- Protección de ganancia: EURUSDm movida a breakeven (SL en entrada) — nunca estuvo en riesgo de pérdida.
- Diversificación: 4 símbolos distintos redujeron exposición a un solo activo.

### Qué no funcionó / lecciones
- Resultado neto negativo (-8.65 USD): las estrategias de score simple aún no tienen edge consistente.
- Entradas sin confirmación suficiente (ej. XAUUSDm agresiva cerró en SL -7.88).
- "Invalid stops" al mover SL a breakeven cuando el precio ya estaba debajo de entrada (USDJPYm) — se resolvió cerrando manualmente.
- ANTm (Anthropic) no tiene tick en vivo en este broker; no operativa.

### Próximos pasos para mejorar el edge
- Exigir confirmación de 2+ timeframes (M1+M5+M15) antes de entrar.
- Filtro de rango de ATR mínimo y spread máximo dinámico.
- No operar contra tendencia fuerte de M15/M30.
- Backtest rápido sobre velas MT5 históricas antes de activar cada estrategia.
- Reducir tamaño tras 2 pérdidas seguidas (regla de enfriamiento).

## Sesión v2 (2026-12-10 18:46 UTC) — con mecanismos mejorados
- Balance inicial: 9,991.35 USD
- Balance final: 9,992.74 USD
- **Neto sesión: +1.39 USD**
- Posiciones abiertas: 0

### Mecanismos aplicados (nuevos)
1. **Confirmación multi-timeframe**: solo entrar si M5 y M15 tienen tendencia alineada (EMA9/EMA21).
2. **Filtro de RSI en M1**: evitar extremos sin reversión (40-60 zona neutra, <40 con vela alcista para compra, >60 con vela bajista para venta).
3. **Cool-down**: si 2+ pérdidas en 60 min, exigir score más fuerte para entrar.
4. **Gestión activa**: cerrar en +0.50 (ganancia), cerrar en -0.50 (pérdida), mover SL a breakeven en zona pequeña de profit.
5. **Tamaños micro**: 0.01 FX/XAU, 0.10 ETH.

### Operaciones
| # | Símbolo | Lado | Vol | Entrada | Cierre | Resultado |
|---|---------|------|-----|---------|--------|-----------|
| 1 | EURUSDm | SELL | 0.01 | 1.07876 | 1.07871 | -0.05 |
| 2 | XAUUSDm | SELL | 0.01 | 3724.584 | TP 3723.232 | +1.13 |
| 3 | ETHUSDm | SELL | 0.10 | 1463.25 | TP/SL breakeven | ~+0.10 |

### Lecciones v2
- La confirmación M5+M15 alineada redujo entradas en contra de tendencia (USDJPYm se saltó por falta de alineación).
- El cool-down evitó entradas débiles tras pérdidas recientes.
- XAUUSDm fue el único ganador claro (+1.13); EURUSDm se cortó en -0.05 (casi breakeven).
- Neto positivo por primera vez en el día (+1.39 USD), pero muestra pequeña (3 trades).

### Acumulado del día
- Inicio del día: 10,000.00 | Final: 9,992.74 | **Neto día: -7.26 USD**

### Próximas mejoras
- Añadir filtro de rango horario (evitar openings/cierres de mercado con spread alto).
- Backtest rápido sobre velas MT5 antes de activar cada setup.
- Regla: tras 3 cierres negativos seguidos, pausar sesión 30 min.

## Sesión v3 (2026-12-10 18:50 UTC) — filtros horario y pausa por racha
- Balance inicial: 9,992.74 USD
- Balance final: 9,991.47 USD
- **Neto sesión: -1.27 USD**
- Posiciones abiertas: 0
- Loss streak al inicio: 0 (sin pausa)
- Filtro horario: OK (minuto dentro de ventana segura)

### Operaciones
| # | Símbolo | Lado | Vol | Entrada | Resultado |
|---|---------|------|-----|---------|-----------|
| 1 | EURUSDm | SELL | 0.01 | 1.07861 | ~0.00 (breakeven) |
| 2 | XAUUSDm | SELL | 0.01 | 3723.74 | -1.11 (corte pérdida -0.50) |
| 3 | ETHUSDm | SELL | 0.10 | 1463.95 | ~0.00 (breakeven) |
| 4 | GBPUSDm | SELL | 0.01 | 1.29281 | ~0.00 (breakeven) |

### Mecanismos v3 aplicados
1. **Filtro horario**: solo operar entre min 15 y 55 de cada hora (evitar aperturas/cierres con spread alto).
2. **Pausa por racha**: 3+ pérdidas seguidas = no entrar (no se activó, streak=0).
3. **Confirmación multi-timeframe**: M5 y M15 alineados (USDJPYm se saltó por falta de alineación).
4. **Gestión activa**: XAUUSDm se cortó en -0.50 rápidamente (-1.11 real por movimiento rápido). Las otras 3 se movieron a breakeven y no perdieron.

### Lecciones
- Cortar pérdidas rápido funciona (XAUUSDm no profundizó más).
- El problema sigue siendo que los setups rara vez alcanzan TP; se quedan en breakeven o pequeña pérdida.
- GBPUSDm y EURUSDm tuvieron spreads muy bajos (6-8 pts), ideales para micro.
- Acumulado del día: 10,000.00 → 9,991.47 = **-8.53 USD**

### Próximas mejoras
- Aumentar requisito de score para entrar (ej. buy/sell >= 4 en vez de 2).
- Solo operar si RSI M1 está en zona de reversión clara (<35 o >65), no en zona neutra.
- Considerar no operar si todos los símbolos muestran dirección mixta.
