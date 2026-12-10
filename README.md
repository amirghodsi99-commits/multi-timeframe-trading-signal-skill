# Multi-Timeframe Trading Signal Skill

A small, rule-based Python project that generates **BUY / SELL / WAIT** signals and position-management guidance from OHLCV candle data.

> Educational software, not financial advice. Signals are hypotheses, not guarantees. Test with historical data and paper trading before risking capital.

## Strategy overview

- Higher timeframe: EMA 20 / EMA 50 trend filter.
- Lower timeframe: EMA 9 / EMA 21 crossover, RSI confirmation, and ATR-based stop distance.
- Long only when the higher-timeframe trend is bullish; short only when bearish.
- Stop: 1.5 × ATR from the latest close.
- Target: 2 × the initial risk (2R).
- Existing position: checks stop, target, or opposite crossover for an exit.

This is a deliberately simple baseline. It does not include exchange connectivity, order placement, fees, slippage, funding, or position sizing.

## Requirements

- Python 3.10+
- pandas
- numpy

Install:

```bash
python -m pip install -r requirements.txt
```

## Input data

Provide two CSV files, one for the higher timeframe and one for the lower timeframe. Each must contain:

`timestamp, open, high, low, close, volume`

Example:

```bash
python signal.py --higher examples/higher_4h.csv --lower examples/lower_15m.csv --position flat
```

For an existing long or short:

```bash
python signal.py --higher higher.csv --lower lower.csv --position long --entry 65000 --stop 64200 --target 66600
```

The script prints one JSON object. Use `--position flat`, `long`, or `short`.

## Important data rule

The higher-timeframe candles must be completed candles only, and the lower-timeframe file must be sorted oldest to newest. Do not mix symbols or quote currencies. For a live system, make sure you do not evaluate an unfinished candle unless your strategy explicitly intends to.

## Strategy parameters

Edit the constants near the top of `signal.py` to change EMA lengths, RSI thresholds, ATR stop multiplier, or reward/risk.

## Testing

Run:

```bash
python signal.py --higher examples/higher_4h.csv --lower examples/lower_15m.csv
```

The included example files are synthetic demonstration data, not market data and not evidence of profitability.

## GitHub upload

1. Sign in to https://github.com and click **New repository**.
2. Name it `multi-timeframe-trading-signal-skill`.
3. Choose Public or Private, then click **Create repository**.
4. On the repository page choose **Add file → Upload files**.
5. Upload the contents of this folder (README, `signal.py`, `requirements.txt`, `.gitignore`, and `examples/`).
6. Click **Commit changes**.

Alternatively, with Git installed, open a terminal inside this folder:

```bash
git init
git add .
git commit -m "Initial multi-timeframe trading signal skill"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/multi-timeframe-trading-signal-skill.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username. Keep API keys and passwords out of GitHub; this starter project does not need any.

## Is this an agent skill?

This repository is a runnable Python signal engine. If you intend to use it as a skill inside a specific AI agent platform, add that platform's required skill manifest/instructions. The `SKILL.md` file here describes how an agent should use this engine, but platform-specific discovery rules may differ.
