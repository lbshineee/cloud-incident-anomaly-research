import argparse
from pathlib import Path
from typing import Dict, Iterable, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.preprocessing import StandardScaler

INCIDENT_SCENARIOS = {"latency_spike", "error_spike", "auth_abuse", "worker_backlog"}


def load_logs(path: str) -> pd.DataFrame:
    df = pd.read_json(path, lines=True)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df["is_error"] = df["status_code"] >= 500
    df["is_auth_failure"] = (df["endpoint"] == "/api/login") & (df["auth_success"] == False)
    df["is_incident"] = df["scenario"].isin(INCIDENT_SCENARIOS)
    return df.sort_values("timestamp")


def aggregate_windows(df: pd.DataFrame, window: str = "1min") -> pd.DataFrame:
    grouped = df.set_index("timestamp").groupby(pd.Grouper(freq=window))
    agg = grouped.agg(
        request_count=("endpoint", "count"),
        avg_duration_ms=("duration_ms", "mean"),
        p95_duration_ms=("duration_ms", lambda x: np.percentile(x, 95) if len(x) else 0),
        error_rate=("is_error", "mean"),
        auth_failure_rate=("is_auth_failure", "mean"),
        incident_window=("is_incident", "max"),
    ).reset_index()
    agg.fillna(0, inplace=True)
    agg["incident_window"] = agg["incident_window"].astype(int)
    return agg


def threshold_detector(windows: pd.DataFrame) -> pd.Series:
    return (
        (windows["p95_duration_ms"] > 500)
        | (windows["error_rate"] > 0.12)
        | (windows["auth_failure_rate"] > 0.20)
    ).astype(int)


def rolling_zscore_detector(windows: pd.DataFrame, lookback: int = 10, z_threshold: float = 3.0) -> pd.Series:
    scores = []
    metrics = ["p95_duration_ms", "error_rate", "auth_failure_rate"]

    for idx, row in windows.iterrows():
        if idx < lookback:
            scores.append(0)
            continue
        history = windows.iloc[idx - lookback : idx]
        flagged = False
        for metric in metrics:
            mean = history[metric].mean()
            std = history[metric].std(ddof=0)
            if std == 0:
                continue
            z = abs((row[metric] - mean) / std)
            if z >= z_threshold:
                flagged = True
                break
        scores.append(1 if flagged else 0)
    return pd.Series(scores, index=windows.index)


def isolation_forest_detector(windows: pd.DataFrame) -> pd.Series:
    features = windows[["request_count", "avg_duration_ms", "p95_duration_ms", "error_rate", "auth_failure_rate"]].copy()
    scaler = StandardScaler()
    X = scaler.fit_transform(features)

    model = IsolationForest(n_estimators=200, contamination=0.18, random_state=42)
    preds = model.fit_predict(X)
    return pd.Series((preds == -1).astype(int), index=windows.index)


def detection_latency_minutes(windows: pd.DataFrame, predictions: pd.Series) -> float:
    incident_indices = windows.index[windows["incident_window"] == 1].tolist()
    if not incident_indices:
        return float("nan")

    latencies = []
    in_incident = False
    start_idx = None

    for idx in windows.index:
        is_incident = windows.loc[idx, "incident_window"] == 1
        if is_incident and not in_incident:
            in_incident = True
            start_idx = idx
        if in_incident and is_incident and predictions.loc[idx] == 1:
            latencies.append(idx - start_idx)
            in_incident = False
            start_idx = None
        if in_incident and not is_incident:
            in_incident = False
            start_idx = None

    return float(np.mean(latencies)) if latencies else float("nan")


def evaluate_method(name: str, y_true: pd.Series, y_pred: pd.Series, windows: pd.DataFrame) -> Dict[str, float | str]:
    fp = int(((y_pred == 1) & (y_true == 0)).sum())
    tn = int(((y_pred == 0) & (y_true == 0)).sum())
    false_positive_rate = fp / (fp + tn) if (fp + tn) else 0.0

    return {
        "method": name,
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
        "false_positive_rate": false_positive_rate,
        "detection_latency_min": detection_latency_minutes(windows, y_pred),
        "flagged_windows": int(y_pred.sum()),
    }


def run_experiment(input_path: str, output_dir: str) -> Tuple[pd.DataFrame, pd.DataFrame]:
    df = load_logs(input_path)
    windows = aggregate_windows(df)
    y_true = windows["incident_window"]

    predictions = {
        "threshold": threshold_detector(windows),
        "rolling_zscore": rolling_zscore_detector(windows),
        "isolation_forest": isolation_forest_detector(windows),
    }

    metrics = pd.DataFrame([
        evaluate_method(name, y_true, pred, windows) for name, pred in predictions.items()
    ])

    events = windows[["timestamp", "incident_window", "p95_duration_ms", "error_rate", "auth_failure_rate"]].copy()
    for name, pred in predictions.items():
        events[f"{name}_flag"] = pred.values

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    metrics.to_csv(out / "metrics.csv", index=False)
    events.to_csv(out / "detection_events.csv", index=False)

    return metrics, events


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/synthetic_logs.jsonl")
    parser.add_argument("--output-dir", default="experiments/results")
    args = parser.parse_args()

    metrics, _ = run_experiment(args.input, args.output_dir)
    print(metrics.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
