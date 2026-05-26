import numpy as np
from datetime import datetime, timedelta
from typing import Any

def detect_anomalies_zscore(
    timestamps: list[datetime],
    values: list[float],
    threshold: float = 3.0
) -> list[dict[str, Any]]:
    """
    Detects anomalies in a time series using standard Z-Score.
    Z = (x - mean) / std
    An observation is classified as an anomaly if |Z| > threshold.
    """
    if len(values) < 3:
        return []

    np_vals = np.array(values, dtype=np.float64)
    mean = np.mean(np_vals)
    std = np.std(np_vals)

    if std == 0:
        return []

    anomalies = []
    for i, val in enumerate(values):
        z_score = float((val - mean) / std)
        if abs(z_score) > threshold:
            anomalies.append({
                "index": i,
                "time": timestamps[i],
                "value": val,
                "z_score": z_score,
                "threshold_lower": float(mean - threshold * std),
                "threshold_upper": float(mean + threshold * std),
                "deviation": float(abs(val - mean))
            })

    return anomalies


def compute_time_series_forecast(
    timestamps: list[datetime],
    values: list[float],
    steps: int = 14
) -> list[dict[str, Any]]:
    """
    Computes a time-series forecast using a linear trend model with
    uncertainty bounds estimated from the standard deviation of residuals.
    Projects `steps` days into the future.
    """
    if len(values) < 2:
        return []

    # Convert timestamps to days elapsed since the start
    start_time = min(timestamps)
    x = np.array([(t - start_time).total_seconds() / 86400.0 for t in timestamps], dtype=np.float64)
    y = np.array(values, dtype=np.float64)

    # Fit a linear model: y = m*x + c
    slope, intercept = np.polyfit(x, y, 1)

    # Compute residuals and standard error of prediction
    predictions = slope * x + intercept
    residuals = y - predictions
    residual_std = np.std(residuals) if len(residuals) > 1 else 0.0
    if residual_std == 0:
        # Fallback std in case of perfect fit
        residual_std = float(np.mean(y) * 0.05) if np.mean(y) != 0 else 1.0

    # Determine time interval of history to extrapolate forward
    last_time = max(timestamps)
    # Estimate the average interval or default to 1 day
    if len(timestamps) > 1:
        avg_diff_seconds = np.mean([
            (timestamps[i] - timestamps[i-1]).total_seconds()
            for i in range(1, len(timestamps))
        ])
        interval = timedelta(seconds=max(float(avg_diff_seconds), 3600))
    else:
        interval = timedelta(days=1)

    forecast_results = []
    current_time = last_time
    for step in range(1, steps + 1):
        current_time += interval
        future_day = (current_time - start_time).total_seconds() / 86400.0
        predicted_val = float(slope * future_day + intercept)
        
        # 95% confidence interval using 1.96 * standard deviation of residuals
        margin_of_error = float(1.96 * residual_std)
        confidence_lower = predicted_val - margin_of_error
        confidence_upper = predicted_val + margin_of_error

        forecast_results.append({
            "time": current_time,
            "predicted_value": predicted_val,
            "confidence_lower": confidence_lower,
            "confidence_upper": confidence_upper
        })

    return forecast_results
