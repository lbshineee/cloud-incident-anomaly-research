# AI-Assisted Log Anomaly Detection for Cloud Incident Triage

## Abstract

This project investigates whether lightweight statistical and machine-learning methods can detect cloud-service incidents from structured application logs. I simulated a small microservice environment, generated normal and anomalous logs, injected controlled incident windows, aggregated logs into one-minute features, and compared threshold, rolling z-score, and Isolation Forest detectors. The experiment evaluates precision, recall, F1 score, false-positive rate, and detection latency.

## Motivation

Cloud incidents often begin as weak signals: elevated latency, intermittent 5xx errors, failed authentication bursts, or background queue saturation. In production, engineers need fast and interpretable triage signals. This project studies the tradeoff between simple explainable baselines and unsupervised anomaly detection.

## Research Question

How accurately and quickly can lightweight anomaly-detection methods identify injected cloud-service incidents from structured logs?

## System Design

The simulated environment contains:

- API service with search, login, order, and checkout endpoints
- Worker service simulating asynchronous job processing
- Structured JSON log events
- Synthetic traffic and incident generation
- Offline experiment pipeline for reproducible evaluation

Each log event includes timestamp, service, endpoint, method, status code, duration, user id, scenario label, error type, and authentication result.

## Incident Scenarios

1. **Latency spike**: checkout/login/search endpoints experience higher duration.
2. **Error spike**: order/checkout/search endpoints return elevated 5xx errors.
3. **Authentication abuse**: login failures increase sharply.
4. **Worker backlog**: background jobs experience long processing times and occasional failures.

## Methods

### Threshold Baseline

A window is flagged when p95 latency, error rate, or authentication failure rate crosses a fixed threshold.

### Rolling Z-Score

A window is flagged when a metric deviates strongly from a recent rolling history.

### Isolation Forest

An unsupervised model flags anomalous one-minute feature windows using request count, average duration, p95 duration, error rate, and authentication failure rate.

## Evaluation Metrics

- Precision
- Recall
- F1 score
- False-positive rate
- Detection latency in minutes
- Number of flagged windows

## Results

Run:

```bash
bash scripts/run_local_experiment.sh
```

Then inspect:

```text
experiments/results/metrics.csv
experiments/results/detection_events.csv
```

Sample run generated 12,000 synthetic events across 150 one-minute windows.

| Method | Precision | Recall | F1 | False-positive rate | Detection latency |
|---|---:|---:|---:|---:|---:|
| Threshold | 1.000 | 0.875 | 0.933 | 0.000 | 0.071 min |
| Rolling z-score | 0.421 | 0.167 | 0.239 | 0.108 | 0.875 min |
| Isolation Forest | 1.000 | 0.562 | 0.720 | 0.000 | 0.630 min |

In this controlled synthetic experiment, thresholding performed best because the incident injections were sharp and aligned with the selected latency/error/authentication thresholds. Isolation Forest achieved perfect precision but lower recall, suggesting that it avoided false positives while missing some incident windows. Rolling z-score was less effective because incident transitions and local variance caused unstable baseline estimates.

## Discussion

Expected tradeoffs:

- Threshold rules are interpretable and useful for known incidents, but they require manual tuning.
- Rolling z-score can adapt to local history but may generate false positives during natural traffic variation.
- Isolation Forest can detect multi-feature anomalies, but its outputs require more explanation and validation before production use.

## Limitations

- Synthetic logs may not capture the complexity of real production systems.
- Incident labels are injected and therefore cleaner than real-world incidents.
- Feature aggregation is simple and may lose sequence-level information.
- The model does not yet incorporate traces, dependency graphs, or topology.

## Future Work

- Evaluate on public log datasets such as HDFS, BGL, or Thunderbird.
- Add OpenTelemetry traces and correlate spans with logs.
- Add LLM-based incident summarization after detection.
- Use Kubernetes and chaos engineering to create more realistic failures.
- Add MITRE ATT&CK mapping for authentication-abuse scenarios.

## Interview Summary

I built a reproducible cloud observability research project to compare anomaly-detection methods for incident triage. I generated structured logs, injected controlled incident windows, aggregated features, and evaluated multiple baselines using precision, recall, false-positive rate, and detection latency. The project helped me understand the tradeoff between simple explainable rules and unsupervised detection methods for production reliability and security workflows.
