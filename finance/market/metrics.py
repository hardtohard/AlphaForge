from __future__ import annotations

import math
import statistics
from collections.abc import Sequence


def compute_market_metrics(records: list[dict], benchmark_records: list[dict] | None = None) -> dict[str, float]:
    closes = _clean_series(records, "close")
    volumes = _clean_series(records, "volume")
    if len(closes) < 60:
        raise ValueError("not enough market bars to compute metrics")

    returns = _returns(closes)
    metrics = {
        "price": closes[-1],
        "return_1m": _period_return(closes, 21),
        "return_3m": _period_return(closes, 63),
        "ma50_distance": _ma_distance(closes, 50),
        "ma200_distance": _ma_distance(closes, min(200, len(closes))),
        "rsi14": _rsi(closes, 14),
        "volume_zscore": _zscore(volumes[-20:]) if len(volumes) >= 20 else 0.0,
        "volatility_30d": _annualized_volatility(returns[-30:]),
        "max_drawdown_6m": _max_drawdown(closes[-126:]),
    }
    if benchmark_records:
        benchmark_closes = _clean_series(benchmark_records, "close")
        benchmark_returns = _returns(benchmark_closes)
        aligned_asset, aligned_benchmark = _align_tail(returns, benchmark_returns)
        metrics["beta"] = _beta(aligned_asset, aligned_benchmark)
        metrics["correlation_spy"] = _correlation(aligned_asset, aligned_benchmark)
    else:
        metrics["beta"] = 1.0
        metrics["correlation_spy"] = 0.0
    return metrics


def _clean_series(records: list[dict], key: str) -> list[float]:
    values: list[float] = []
    for record in records:
        value = record.get(key)
        if value is None:
            continue
        values.append(float(value))
    return values


def _returns(values: Sequence[float]) -> list[float]:
    return [(values[i] / values[i - 1]) - 1 for i in range(1, len(values)) if values[i - 1] > 0]


def _period_return(values: Sequence[float], days: int) -> float:
    if len(values) <= days or values[-days - 1] <= 0:
        return 0.0
    return values[-1] / values[-days - 1] - 1


def _ma_distance(values: Sequence[float], window: int) -> float:
    window = min(window, len(values))
    avg = statistics.fmean(values[-window:])
    if avg <= 0:
        return 0.0
    return values[-1] / avg - 1


def _rsi(values: Sequence[float], window: int) -> float:
    if len(values) <= window:
        return 50.0
    deltas = [values[i] - values[i - 1] for i in range(len(values) - window, len(values))]
    gains = [delta for delta in deltas if delta > 0]
    losses = [-delta for delta in deltas if delta < 0]
    avg_gain = statistics.fmean(gains) if gains else 0.0
    avg_loss = statistics.fmean(losses) if losses else 0.0
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def _annualized_volatility(returns: Sequence[float]) -> float:
    if len(returns) < 2:
        return 0.0
    return statistics.stdev(returns) * math.sqrt(252)


def _zscore(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    stdev = statistics.stdev(values)
    if stdev == 0:
        return 0.0
    return (values[-1] - statistics.fmean(values)) / stdev


def _max_drawdown(values: Sequence[float]) -> float:
    peak = values[0]
    worst = 0.0
    for value in values:
        peak = max(peak, value)
        if peak > 0:
            worst = min(worst, value / peak - 1)
    return worst


def _align_tail(asset: Sequence[float], benchmark: Sequence[float]) -> tuple[list[float], list[float]]:
    size = min(len(asset), len(benchmark), 252)
    if size <= 2:
        return [], []
    return list(asset[-size:]), list(benchmark[-size:])


def _beta(asset: Sequence[float], benchmark: Sequence[float]) -> float:
    if len(asset) < 2 or len(benchmark) < 2:
        return 1.0
    mean_asset = statistics.fmean(asset)
    mean_benchmark = statistics.fmean(benchmark)
    covariance = sum((a - mean_asset) * (b - mean_benchmark) for a, b in zip(asset, benchmark)) / (len(asset) - 1)
    variance = statistics.variance(benchmark)
    if variance == 0:
        return 1.0
    return covariance / variance


def _correlation(asset: Sequence[float], benchmark: Sequence[float]) -> float:
    if len(asset) < 2 or len(benchmark) < 2:
        return 0.0
    stdev_asset = statistics.stdev(asset)
    stdev_benchmark = statistics.stdev(benchmark)
    if stdev_asset == 0 or stdev_benchmark == 0:
        return 0.0
    mean_asset = statistics.fmean(asset)
    mean_benchmark = statistics.fmean(benchmark)
    covariance = sum((a - mean_asset) * (b - mean_benchmark) for a, b in zip(asset, benchmark)) / (len(asset) - 1)
    return covariance / (stdev_asset * stdev_benchmark)
