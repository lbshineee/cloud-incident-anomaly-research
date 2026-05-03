#!/usr/bin/env bash
set -euo pipefail

python experiments/generate_synthetic_logs.py --output data/synthetic_logs.jsonl --minutes 150 --events-per-minute 80 --seed 42
python experiments/anomaly_detector.py --input data/synthetic_logs.jsonl --output-dir experiments/results

echo ""
echo "Experiment complete. Results written to experiments/results/metrics.csv and experiments/results/detection_events.csv"
