# Detecting incidents in synthetic service logs

Which detector raises the first alert, and which keeps flagging a problem while it lasts? On four simulated incidents, a rolling z-score flagged every incident in its first minute but caught only 8 of 48 incident minutes. Fixed thresholds caught 42 and produced no false alarms in the 102 normal minutes.

## Run the offline experiment

From the repository root, use Python 3.11 and Bash. The run replaces the generated logs and both result CSVs. Use a fresh checkout if you want to keep an earlier run.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash scripts/run_local_experiment.sh
```

[The script](scripts/run_local_experiment.sh) uses seed 42 to generate 80 events per minute for 150 minutes. The [generator](experiments/generate_synthetic_logs.py) writes 12,000 events to `data/synthetic_logs.jsonl`. The [detector](experiments/anomaly_detector.py) groups them into one-minute UTC windows. Docker is optional. The local API and worker in [Docker Compose](docker-compose.yml) run separately from this evaluation.

## Results for seed 42

The [window predictions](experiments/results/detection_events.csv) give the counts below. [Summary metrics](experiments/results/metrics.csv) include precision, recall and F1 for individual minutes.

| Method | True positives | False positives | Missed minutes | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Fixed thresholds | 42 | 0 | 6 | 100% | 87.5% | 0.933 |
| Rolling z-score | 8 | 11 | 40 | 42.1% | 16.7% | 0.239 |
| Isolation Forest | 27 | 0 | 21 | 100% | 56.25% | 0.720 |

Each incident lasts 12 minutes. The table shows how many minutes each method flagged within that episode.

| Injected condition | UTC start on April 29, 2026 | Fixed | Rolling | Isolation Forest |
|---|---|---:|---:|---:|
| Latency spike | 12:30 | 12 | 3 | 8 |
| Server errors | 13:00 | 12 | 2 | 12 |
| Failed logins | 13:30 | 7 | 2 | 2 |
| Slower worker jobs | 14:00 | 11 | 1 | 5 |

All three methods flagged at least one minute in each incident. Counting only the first flagged window in each episode, the mean offsets were 0.25 minutes for fixed thresholds, 0 for rolling z-score and 1.5 for Isolation Forest. A zero means the first window was flagged. It does not measure elapsed time to receive an alert. These offsets come directly from the window predictions. The current `detection_latency_min` summary field restarts its timer after each flag and should be excluded from episode-level comparisons.

## How to interpret the comparison

- Fixed rules trigger when p95 duration exceeds 500 ms, the 5xx fraction exceeds 12%, or failed logins exceed 20% of **all events**. With 80 events per minute, 16 failures fall exactly on the cutoff. It takes 17 to cross it.
- The rolling detector compares the same three signals against the preceding ten windows. It flags absolute z-scores of at least three and skips signals with zero historical variance. A sustained incident becomes part of the baseline.
- Isolation Forest also uses event count and mean duration. The model fits and scores all 150 windows together with contamination set to 18%. That setting corresponds to 27 flagged windows in this run. The model has access to future observations during fitting.

The fixed rules match the abrupt changes in this simulation. A useful follow-up would train on earlier windows and test on unseen runs with variable request rates, gradual failures and different incident lengths.
