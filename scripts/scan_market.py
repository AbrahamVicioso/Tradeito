#!/usr/bin/env python3
"""Scan multiple MT5 symbols and score BUY/SELL bias (read-only)."""
from __future__ import annotations
import argparse
import os

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--symbols', default='EURUSDm,USDJPYm,XAUUSDm,BTCUSDm,ETHUSDm')
    ap.add_argument('--terminal', default=r'C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe')
    args = ap.parse_args()

    import MetaTrader5 as mt5
    import numpy as np

    assert mt5.initialize(path=args.terminal), mt5.last_error()
    symbols = [s.strip() for s in args.symbols.split(',') if s.strip()]

    def ema(arr,n):
        k=2/(n+1); e=arr[:n].mean()
        for v in arr[n:]: e=v*k+e*(1-k)
        return float(e)
    def rsi(arr,n=14):
        d=np.diff(arr[-(n+1):]); g=np.where(d>0,d,0).mean(); l=np.where(d<0,-d,0).mean()
        return 100.0 if l==0 else float(100-100/(1+g/l))
    def atr(h,l,c,n=14):
        trs=[]
        for i in range(1,len(c)):
            trs.append(max(h[i]-l[i], abs(h[i]-c[i-1]), abs(l[i]-c[i-1])))
        return float(np.mean(trs[-n:]))

    print('symbol\tdir\tbuy\tsell\trsi_m5\trsi_m1\tspread_pts\tlast\tatr')
    for sym in symbols:
        mt5.symbol_select(sym, True)
        info = mt5.symbol_info(sym)
        tick = mt5.symbol_info_tick(sym)
        rates = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M5, 0, 100)
        rates1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M1, 0, 100)
        if not info or not tick or rates is None or rates1 is None or tick.bid == 0:
            print(f'{sym}\tNO_DATA')
            continue
        closes=np.array([r['close'] for r in rates],dtype=float)
        highs=np.array([r['high'] for r in rates],dtype=float)
        lows=np.array([r['low'] for r in rates],dtype=float)
        opens=np.array([r['open'] for r in rates],dtype=float)
        c1=np.array([r['close'] for r in rates1],dtype=float)
        rsi5=rsi(closes,14); rsi1=rsi(c1,14)
        ema9=ema(closes,9); ema21=ema(closes,21)
        atr14=atr(highs,lows,closes,14)
        spread=(tick.ask-tick.bid)/info.point
        mom=closes[-1]-closes[-4]
        sell=buy=0
        if ema9<ema21: sell+=2
        else: buy+=2
        if rsi5>55: sell+=1
        if rsi5<45: buy+=1
        if mom<0: sell+=1
        else: buy+=1
        if rsi1>55: sell+=1
        if rsi1<45: buy+=1
        if closes[-1] < opens[-1]: sell+=1
        else: buy+=1
        if rsi5>68: sell+=2
        if rsi5<32: buy+=2
        direction='SELL' if sell>=buy+1 else ('BUY' if buy>=sell+1 else 'HOLD')
        print(f'{sym}\t{direction}\t{buy}\t{sell}\t{rsi5:.1f}\t{rsi1:.1f}\t{spread:.0f}\t{closes[-1]:.5f}\t{atr14:.5f}')

    mt5.shutdown()

if __name__ == '__main__':
    main()
