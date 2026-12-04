import json
import numpy as np
import pandas as pd
from scipy import stats
from utils import DATA_PATH, read_data

def detect_anomalies(metric: str = "revenue", z_threshold: float = 2.0, iqr_threshold: float = 1.5) -> str:
    """
    Detect unusual/anomalous transactions in a numeric column using Z-score and IQR rules.
    Args:
        metric: Numeric column to inspect (default: 'revenue'). 
        z_threshold: Z-score threshold above which records are flagged as anomalies (default: 2.0). 
        iqr_threshold: iqr method threshold above which reocords are flagged as anomalies (default: 1.5)
    """
    DATA = read_data(DATA_PATH)

    if metric not in DATA.columns or not pd.api.types.is_numeric_dtype(DATA[metric]):
        return json.dumps({"error": f"Column '{metric}' is not numeric or does not exist"})
    if z_threshold <= 0:
        return json.dumps({"error": "z_threshold must be positive"})
    if z_threshold <= 0 or iqr_threshold <= 0:
        return json.dumps({"error": "Thresholds must be positive"})

    series = DATA[metric]
    z_scores = np.abs(stats.zscore(series))

    q1, q3 = series.quantile(0.25), series.quantile(0.75)
    iqr = q3 - q1
    upper_iqr = q3 + iqr_threshold * iqr
    lower_iqr = q1 - iqr_threshold * iqr

    anomalies = DATA[(z_scores >= z_threshold) | (series > upper_iqr) | (series < lower_iqr)].copy()
    anomalies["z_score"] = np.round(z_scores[anomalies.index], 2)
    anomalies = anomalies.sort_values(by=metric, ascending=False)

    return json.dumps({
        "metric": metric,
        "z_threshold": z_threshold,
        "mean": round(float(series.mean()), 2),
        "std": round(float(series.std()), 2),
        "iqr_upper_bound": round(float(upper_iqr), 2),
        "iqr_lower_bound": round(float(lower_iqr), 2),
        "anomalies_count": int(len(anomalies)),
        "top_anomalies": anomalies.head(10).to_dict(orient="records"),
    }, ensure_ascii=False)
