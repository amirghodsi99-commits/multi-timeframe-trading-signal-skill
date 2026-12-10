---
name: multi-timeframe-trading-signals
description: Analyze completed OHLCV candles on a higher and lower timeframe and return rule-based BUY, SELL, WAIT, or EXIT guidance with entry, stop, target, and rationale. Use only when the user supplies market candle data or a trusted data connector is available.
---

# Multi-Timeframe Trading Signals

## Purpose
Generate a transparent, rule-based technical signal. Never claim certainty or guaranteed profit.

## Required inputs
- Symbol and quote currency.
- Completed OHLCV candles for a higher timeframe and a lower timeframe.
- If managing an open trade: position side, entry price, stop, and target.

## Procedure
1. Validate that each dataset has timestamp, open, high, low, close, volume; timestamps are ordered; prices are positive.
2. Run `signal.py` using the two CSV datasets.
3. Report the action, direction, entry reference, stop, target, reward/risk, and concise rationale.
4. State that WAIT means no setup currently meets the rules.
5. If data is missing, stale, mixed-symbol, or includes unfinished candles, do not fabricate a signal; request corrected data.
6. Never place orders or represent the output as a guaranteed prediction.

## Risk and limitations
This baseline uses EMA trend filters, RSI confirmation, and ATR stops. It does not account for fees, slippage, liquidity, funding, news, or portfolio exposure. Require backtesting and paper trading before live use.
