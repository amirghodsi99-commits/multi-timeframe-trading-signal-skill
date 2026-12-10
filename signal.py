import argparse
import json
import numpy as np
import pandas as pd

# Baseline parameters; tune only after out-of-sample testing.
HTF_FAST_EMA = 20
HTF_SLOW_EMA = 50
LTF_FAST_EMA = 9
LTF_SLOW_EMA = 21
RSI_PERIOD = 14
ATR_PERIOD = 14
RSI_LONG_MIN = 50
RSI_SHORT_MAX = 50
ATR_STOP_MULTIPLIER = 1.5
REWARD_RISK = 2.0


def load_candles(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = {"timestamp", "open", "high", "low", "close", "volume"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"{path}: missing columns: {sorted(missing)}")
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=list(required)).sort_values("timestamp").reset_index(drop=True)
    if len(df) < 60:
        raise ValueError(f"{path}: at least 60 valid candles are required.")
    if (df[["open", "high", "low", "close"]] <= 0).any().any():
        raise ValueError(f"{path}: OHLC prices must be positive.")
    if (df["high"] < df[["open", "close", "low"]].max(axis=1)).any():
        raise ValueError(f"{path}: found a high below open/close/low.")
    if (df["low"] > df[["open", "close", "high"]].min(axis=1)).any():
        raise ValueError(f"{path}: found a low above open/close/high.")
    return df


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    x = df.copy()
    x["ema_fast"] = x["close"].ewm(span=LTF_FAST_EMA, adjust=False).mean()
    x["ema_slow"] = x["close"].ewm(span=LTF_SLOW_EMA, adjust=False).mean()

    delta = x["close"].diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / RSI_PERIOD, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / RSI_PERIOD, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    x["rsi"] = 100 - (100 / (1 + rs))

    prev_close = x["close"].shift(1)
    tr = pd.concat([
        x["high"] - x["low"],
        (x["high"] - prev_close).abs(),
        (x["low"] - prev_close).abs()
    ], axis=1).max(axis=1)
    x["atr"] = tr.ewm(alpha=1 / ATR_PERIOD, adjust=False).mean()
    return x


def trend_direction(higher: pd.DataFrame) -> str:
    h = higher.copy()
    h["ema_fast"] = h["close"].ewm(span=HTF_FAST_EMA, adjust=False).mean()
    h["ema_slow"] = h["close"].ewm(span=HTF_SLOW_EMA, adjust=False).mean()
    last = h.iloc[-1]
    if last["ema_fast"] > last["ema_slow"]:
        return "bullish"
    if last["ema_fast"] < last["ema_slow"]:
        return "bearish"
    return "neutral"


def build_signal(higher: pd.DataFrame, lower: pd.DataFrame,
                 position: str = "flat", entry=None, stop=None, target=None) -> dict:
    trend = trend_direction(higher)
    x = add_indicators(lower)
    last, prev = x.iloc[-1], x.iloc[-2]

    needed = ["ema_fast", "ema_slow", "rsi", "atr"]
    if last[needed].isna().any() or last["atr"] <= 0:
        return {"action": "WAIT", "reason": "Not enough clean data to calculate indicators."}

    cross_up = prev["ema_fast"] <= prev["ema_slow"] and last["ema_fast"] > last["ema_slow"]
    cross_down = prev["ema_fast"] >= prev["ema_slow"] and last["ema_fast"] < last["ema_slow"]
    price = float(last["close"])
    atr = float(last["atr"])

    if position == "long":
        if stop is not None and price <= stop:
            return {"action": "EXIT", "direction": "LONG", "reason": "Price is at or below the supplied stop."}
        if target is not None and price >= target:
            return {"action": "EXIT", "direction": "LONG", "reason": "Price reached the supplied target."}
        if cross_down:
            return {"action": "EXIT", "direction": "LONG", "reason": "Lower-timeframe EMA bearish crossover."}
        return {"action": "HOLD", "direction": "LONG", "last_close": price,
                "reason": "No configured exit condition is currently met."}

    if position == "short":
        if stop is not None and price >= stop:
            return {"action": "EXIT", "direction": "SHORT", "reason": "Price is at or above the supplied stop."}
        if target is not None and price <= target:
            return {"action": "EXIT", "direction": "SHORT", "reason": "Price reached the supplied target."}
        if cross_up:
            return {"action": "EXIT", "direction": "SHORT", "reason": "Lower-timeframe EMA bullish crossover."}
        return {"action": "HOLD", "direction": "SHORT", "last_close": price,
                "reason": "No configured exit condition is currently met."}

    if trend == "bullish" and cross_up and last["rsi"] >= RSI_LONG_MIN:
        risk = ATR_STOP_MULTIPLIER * atr
        sl = price - risk
        tp = price + REWARD_RISK * risk
        return {"action": "BUY", "direction": "LONG", "entry_reference": price,
                "stop_loss": sl, "take_profit": tp, "risk_reward": REWARD_RISK,
                "higher_timeframe_trend": trend, "rsi": round(float(last["rsi"]), 2),
                "reason": "Higher-timeframe bullish trend, lower-timeframe EMA cross up, RSI confirmation."}

    if trend == "bearish" and cross_down and last["rsi"] <= RSI_SHORT_MAX:
        risk = ATR_STOP_MULTIPLIER * atr
        sl = price + risk
        tp = price - REWARD_RISK * risk
        return {"action": "SELL", "direction": "SHORT", "entry_reference": price,
                "stop_loss": sl, "take_profit": tp, "risk_reward": REWARD_RISK,
                "higher_timeframe_trend": trend, "rsi": round(float(last["rsi"]), 2),
                "reason": "Higher-timeframe bearish trend, lower-timeframe EMA cross down, RSI confirmation."}

    return {"action": "WAIT", "higher_timeframe_trend": trend,
            "last_close": price, "rsi": round(float(last["rsi"]), 2),
            "reason": "No complete trend + crossover + RSI setup."}


def main():
    parser = argparse.ArgumentParser(description="Multi-timeframe rule-based trading signal")
    parser.add_argument("--higher", required=True, help="Higher timeframe OHLCV CSV")
    parser.add_argument("--lower", required=True, help="Lower timeframe OHLCV CSV")
    parser.add_argument("--position", choices=["flat", "long", "short"], default="flat")
    parser.add_argument("--entry", type=float)
    parser.add_argument("--stop", type=float)
    parser.add_argument("--target", type=float)
    args = parser.parse_args()

    if args.position in ("long", "short") and (args.stop is None or args.target is None):
        parser.error("For an open position, supply --stop and --target.")

    higher = load_candles(args.higher)
    lower = load_candles(args.lower)
    result = build_signal(higher, lower, args.position, args.entry, args.stop, args.target)
    result["higher_timeframe_last_candle"] = higher.iloc[-1]["timestamp"].isoformat()
    result["lower_timeframe_last_candle"] = lower.iloc[-1]["timestamp"].isoformat()
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
