# Skill: Market Study (pre-trade)

Checklist antes de abrir una operación.

1. **Estado de cuenta**: balance, equity, posiciones abiertas, margen libre.
2. **Contexto de símbolo**: spread, tick, horario/liquidez, tamaño de contrato.
3. **Multi-timeframe**: M1 (timing), M5 (setup), M15 (sesgo).
4. **Indicadores**: EMA9/21, RSI14, ATR14, momentum, soporte/resistencia reciente.
5. **Régimen**: tendencia o rango. No usar mean-reversion en tendencia fuerte sin confirmación.
6. **Plan**: dirección, entrada, SL, TP, tamaño (lote), riesgo en USD y RR.
7. **Filtros de seguridad**:
   - Sin operar si spread anormal.
   - Máx. posiciones abiertas / por símbolo.
   - Riesgo por trade <= límite.
   - Pérdida diaria no superada.
8. **Ejecución**: enviar orden con SL/TP; confirmar retcode y posición.
9. **Registro**: guardar señal, decisión, resultado en journal/learning log.
