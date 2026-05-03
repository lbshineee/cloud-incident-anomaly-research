# AI-Assisted Log Anomaly Detection for Cloud Incident Triage

A research-style cloud/security observability project designed for Student Researcher / SRE / Security Engineering applications.

This project simulates a small microservice system, generates structured JSON logs under normal and incident conditions, and evaluates multiple anomaly-detection baselines for cloud incident triage.

## Why this project exists

Production systems fail in subtle ways: latency spikes, authentication abuse, database pressure, elevated 5xx rates, and noisy-but-not-fatal degradations. This project studies how quickly and accurately simple detection methods can surface those failures from service logs.

The focus is not only building a web app. The focus is **experiment design, reproducible evaluation, and research communication**.

## Research question

> How well can lightweight statistical and machine-learning methods detect injected cloud-service incidents from structured application logs?

## What is included

- FastAPI API service that emits structured JSON logs
- Worker service that simulates asynchronous job processing
- Traffic generator for normal and anomalous requests
- Synthetic log generator for reproducible experiments
- Anomaly detector comparing:
  - threshold baseline
  - rolling z-score baseline
  - Isolation Forest baseline
- Evaluation metrics:
  - precision
  - recall
  - F1 score
  - false-positive rate
  - detection latency
- Research report template
- Resume bullets tailored for Google Student Researcher / SRE / Security roles
- Docker Compose setup

## Project structure

```text
cloud-incident-anomaly-research/
├── README.md
├── docker-compose.yml
├── requirements.txt
├── .gitignore
├── services/
│   ├── api/app/main.py
│   └── worker/app/worker.py
├── traffic_generator/
│   └── generate_traffic.py
├── experiments/
│   ├── generate_synthetic_logs.py
│   ├── anomaly_detector.py
│   └── results/
├── data/
│   └── sample_logs.jsonl
├── docs/
│   ├── research_report.md
│   └── resume_bullets.md
└── scripts/
    └── run_local_experiment.sh
```

## Fastest way to run the research experiment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
bash scripts/run_local_experiment.sh
```

This generates synthetic logs and evaluates the anomaly detectors.

Expected outputs:

```text
data/synthetic_logs.jsonl
experiments/results/metrics.csv
experiments/results/detection_events.csv
```

## Current sample results

The included experiment run generated 12,000 synthetic events across 150 one-minute windows.

| Method | Precision | Recall | F1 | False-positive rate | Detection latency |
|---|---:|---:|---:|---:|---:|
| Threshold | 1.000 | 0.875 | 0.933 | 0.000 | 0.071 min |
| Rolling z-score | 0.421 | 0.167 | 0.239 | 0.108 | 0.875 min |
| Isolation Forest | 1.000 | 0.562 | 0.720 | 0.000 | 0.630 min |

Interpretation: in this controlled synthetic setup, the fixed threshold baseline performed best because the injected incidents were sharp and aligned with manually chosen thresholds. Isolation Forest detected multi-signal anomalies with no false positives, but missed more incident windows. Rolling z-score was sensitive to local variation and produced more false positives.


## Run the simulated services

```bash
docker compose up --build
```

API service:

```bash
curl http://localhost:8000/health
curl 'http://localhost:8000/api/search?q=test'
curl -X POST http://localhost:8000/api/login -H 'Content-Type: application/json' -d '{"username":"alice","password":"correct-horse"}'
```

Generate live traffic:

```bash
python traffic_generator/generate_traffic.py --base-url http://localhost:8000 --scenario normal --requests 100
python traffic_generator/generate_traffic.py --base-url http://localhost:8000 --scenario auth_abuse --requests 100
python traffic_generator/generate_traffic.py --base-url http://localhost:8000 --scenario latency_spike --requests 100
```

## Incidents simulated

| Incident | Signal | Real-world analogy |
|---|---|---|
| `latency_spike` | Elevated request duration | downstream/database slowdown |
| `error_spike` | Elevated HTTP 500 rate | unstable deploy or dependency failure |
| `auth_abuse` | Elevated failed login rate | credential stuffing or brute force |
| `worker_backlog` | Long job processing time | queue saturation |

## Methods evaluated

### 1. Threshold baseline

Flags a time window if a metric crosses a fixed threshold.

Strength: simple and interpretable.  
Weakness: brittle and manually tuned.

### 2. Rolling z-score

Flags a time window when its value deviates strongly from recent history.

Strength: adaptive to local trends.  
Weakness: can miss slow-moving incidents.

### 3. Isolation Forest

Uses unsupervised anomaly detection over aggregated time-window features.

Strength: captures multi-dimensional anomalies.  
Weakness: needs careful feature design and can be harder to explain.

## How to talk about this in interviews

Good answer:

> I built a reproducible observability research project to compare simple anomaly detection methods for cloud incident triage. I generated structured logs, injected controlled incidents, aggregated logs into time-window features, and evaluated precision, recall, false-positive rate, and detection latency. The main lesson was that simple thresholding is highly interpretable but brittle, while Isolation Forest can capture multi-signal anomalies but needs careful feature engineering and validation.

## Next improvements

- Add OpenTelemetry traces
- Add Prometheus metrics and Grafana dashboard
- Use a public log dataset such as HDFS/BGL/Thunderbird for external validity
- Add LLM-assisted incident summarization after anomaly detection
- Add MITRE ATT&CK mapping for auth-abuse scenarios
- Deploy to Kubernetes and inject failures with chaos testing
