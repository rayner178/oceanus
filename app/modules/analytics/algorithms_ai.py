import numpy as np
from datetime import datetime, timedelta
from typing import Any
from decimal import Decimal

def predict_coral_bleaching(
    timestamps: list[datetime],
    values: list[float],
    mmm_threshold: float = 28.0
) -> dict[str, Any]:
    """
    Predict coral bleaching risk based on Degree Heating Weeks (DHW)
    using sea surface temperature (SST) observations.
    
    A DHW of 1 °C-week represents accumulation of excess heat stress 
    equivalent to 1 °C above the Maximum Monthly Mean (MMM) threshold for one week.
    Only anomalies >= 1.0 °C are accumulated.
    
    Formula:
      Anomalies = Temperature - MMM
      If Anomalies >= 1.0, daily stress = Anomalies / 7.0
      DHW = Sum(daily stress over rolling 12-week window)
    """
    if not timestamps or not values:
        return {
            "degree_heating_weeks": 0.0,
            "sst_anomaly": 0.0,
            "risk_level": "no_stress",
            "confidence_score": 0.0
        }

    # Sort observations chronologically
    sorted_obs = sorted(zip(timestamps, values), key=lambda x: x[0])
    
    # We evaluate heat stress for the latest date in the series
    latest_time, latest_val = sorted_obs[-1]
    
    # SST anomaly for the latest point
    latest_anomaly = max(0.0, latest_val - mmm_threshold)
    
    # Filter observations in the rolling 12-week (84 days) window leading to latest_time
    start_window = latest_time - timedelta(days=84)
    window_obs = [obs for obs in sorted_obs if start_window <= obs[0] <= latest_time]
    
    if not window_obs:
        return {
            "degree_heating_weeks": 0.0,
            "sst_anomaly": latest_anomaly,
            "risk_level": "no_stress",
            "confidence_score": 0.0
        }
        
    # Group by day to compute daily averages (prevents high frequency sensor bias)
    daily_temps: dict[str, list[float]] = {}
    for t, v in window_obs:
        day_key = t.strftime("%Y-%m-%d")
        if day_key not in daily_temps:
            daily_temps[day_key] = []
        daily_temps[day_key].append(v)
        
    daily_averages = {day: np.mean(vals) for day, vals in daily_temps.items()}
    
    # Calculate DHW
    accumulated_stress = 0.0
    active_days_count = len(daily_averages)
    
    for avg_temp in daily_averages.values():
        anomaly = avg_temp - mmm_threshold
        if anomaly >= 1.0:
            # DHW is expressed in °C-weeks (so we divide daily anomaly by 7)
            accumulated_stress += anomaly / 7.0
            
    # Risk Level Classification based on NOAA specifications
    if accumulated_stress == 0.0:
        risk_level = "no_stress"
    elif accumulated_stress < 1.0:
        risk_level = "watch"
    elif accumulated_stress < 4.0:
        risk_level = "warning"
    elif accumulated_stress < 8.0:
        risk_level = "alert_level_1"
    else:
        risk_level = "alert_level_2"
        
    # Confidence score based on data density (percentage of days with readings in the 84-day window)
    data_density = (active_days_count / 84.0) * 100.0
    confidence_score = min(100.0, max(10.0, data_density))
    
    return {
        "degree_heating_weeks": round(accumulated_stress, 2),
        "sst_anomaly": round(latest_anomaly, 2),
        "risk_level": risk_level,
        "confidence_score": round(confidence_score, 2)
    }

def calculate_water_quality_index(
    dissolved_oxygen: float | None = None,
    ph: float | None = None,
    turbidity: float | None = None,
    temperature: float | None = None
) -> dict[str, Any]:
    """
    Calculate Water Quality Index (WQI) based on NSF (National Sanitation Foundation) weights.
    
    Normalized weights for available parameters:
      - Dissolved Oxygen (DO): 0.35
      - pH: 0.25
      - Turbidity: 0.20
      - Temperature: 0.20
      
    If a parameter is missing, weights are re-normalized dynamically among available parameters.
    """
    params = {}
    weights = {}
    
    if dissolved_oxygen is not None:
        params["do"] = dissolved_oxygen
        weights["do"] = 0.35
    if ph is not None:
        params["ph"] = ph
        weights["ph"] = 0.25
    if turbidity is not None:
        params["turbidity"] = turbidity
        weights["turbidity"] = 0.20
    if temperature is not None:
        params["temperature"] = temperature
        weights["temperature"] = 0.20
        
    if not params:
        return {
            "wqi_score": 0.0,
            "wqi_class": "unsuitable",
            "is_pollution_event": True
        }
        
    # Re-normalize weights
    sum_weights = sum(weights.values())
    normalized_weights = {k: v / sum_weights for k, v in weights.items()}
    
    # Calculate sub-indices (q_i) from 0 to 100
    q_scores = {}
    
    # 1. Dissolved Oxygen sub-index
    if "do" in params:
        do_val = params["do"]
        if do_val >= 8.0:
            q_scores["do"] = 100.0
        elif do_val >= 6.0:
            q_scores["do"] = 80.0
        elif do_val >= 4.0:
            q_scores["do"] = 50.0
        elif do_val >= 2.0:
            q_scores["do"] = 25.0
        else:
            q_scores["do"] = 10.0
            
    # 2. pH sub-index
    if "ph" in params:
        ph_val = params["ph"]
        if 6.5 <= ph_val <= 8.5:
            q_scores["ph"] = 100.0
        elif 6.0 <= ph_val < 6.5 or 8.5 < ph_val <= 9.0:
            q_scores["ph"] = 80.0
        elif 5.0 <= ph_val < 6.0 or 9.0 < ph_val <= 9.5:
            q_scores["ph"] = 50.0
        else:
            q_scores["ph"] = 20.0
            
    # 3. Turbidity sub-index
    if "turbidity" in params:
        turb_val = params["turbidity"]
        if turb_val < 5.0:
            q_scores["turbidity"] = 100.0
        elif turb_val < 10.0:
            q_scores["turbidity"] = 90.0
        elif turb_val < 25.0:
            q_scores["turbidity"] = 70.0
        elif turb_val < 50.0:
            q_scores["turbidity"] = 40.0
        else:
            q_scores["turbidity"] = 10.0
            
    # 4. Temperature sub-index
    if "temperature" in params:
        temp_val = params["temperature"]
        if 18.0 <= temp_val <= 26.0:
            q_scores["temperature"] = 100.0
        elif 15.0 <= temp_val < 18.0 or 26.0 < temp_val <= 29.0:
            q_scores["temperature"] = 75.0
        else:
            q_scores["temperature"] = 30.0
            
    # Calculate WQI Score
    wqi_score = sum(q_scores[k] * normalized_weights[k] for k in q_scores)
    
    # Classify WQI
    if wqi_score >= 90.0:
        wqi_class = "excellent"
    elif wqi_score >= 70.0:
        wqi_class = "good"
    elif wqi_score >= 50.0:
        wqi_class = "medium"
    elif wqi_score >= 25.0:
        wqi_class = "poor"
    else:
        wqi_class = "very_poor"
        
    # Trigger pollution event if Quality Class is poor or very poor
    is_pollution = wqi_score < 50.0
    
    return {
        "wqi_score": round(wqi_score, 2),
        "wqi_class": wqi_class,
        "is_pollution_event": is_pollution
    }
