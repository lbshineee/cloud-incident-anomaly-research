import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCENARIOS = ["normal", "latency_spike", "error_spike", "auth_abuse", "worker_backlog"]
ENDPOINTS = ["/health", "/api/search", "/api/login", "/api/orders/{id}", "/api/checkout", "background_job"]


def generate_event(timestamp: datetime, scenario: str) -> dict:
    endpoint = random.choices(
        ENDPOINTS,
        weights=[0.05, 0.25, 0.25, 0.20, 0.15, 0.10],
        k=1,
    )[0]
    service = "worker-service" if endpoint == "background_job" else "api-service"
    method = "WORKER" if endpoint == "background_job" else random.choice(["GET", "POST"])

    status_code = 200
    error_type = None
    auth_success = None

    # Normal duration distribution by endpoint.
    if endpoint == "/api/checkout":
        duration_ms = max(1, random.gauss(130, 30))
    elif endpoint == "/api/login":
        duration_ms = max(1, random.gauss(60, 20))
        auth_success = random.random() > 0.08
        if not auth_success:
            status_code = 401
            error_type = "InvalidCredentials"
    elif endpoint == "background_job":
        duration_ms = max(1, random.gauss(90, 35))
    else:
        duration_ms = max(1, random.gauss(45, 18))

    # Inject incidents.
    if scenario == "latency_spike" and endpoint in ["/api/checkout", "/api/login", "/api/search"]:
        duration_ms *= random.uniform(5, 12)
    elif scenario == "error_spike" and endpoint in ["/api/orders/{id}", "/api/checkout", "/api/search"]:
        if random.random() < 0.45:
            status_code = random.choice([500, 502, 503])
            error_type = random.choice(["DatabaseTimeout", "DependencyFailure", "PaymentProviderUnavailable"])
            duration_ms *= random.uniform(2, 5)
    elif scenario == "auth_abuse" and endpoint == "/api/login":
        auth_success = random.random() > 0.75
        if not auth_success:
            status_code = 401
            error_type = "InvalidCredentials"
        duration_ms *= random.uniform(0.8, 1.5)
    elif scenario == "worker_backlog" and endpoint == "background_job":
        duration_ms *= random.uniform(8, 16)
        if random.random() < 0.15:
            status_code = 500
            error_type = "JobFailure"

    # Rare background noise.
    if scenario == "normal" and random.random() < 0.01:
        status_code = 500
        error_type = "TransientFailure"

    return {
        "timestamp": timestamp.isoformat(),
        "service": service,
        "endpoint": endpoint,
        "method": method,
        "status_code": status_code,
        "duration_ms": round(duration_ms, 2),
        "user_id": f"user-{random.randint(1, 200)}" if endpoint == "/api/login" else None,
        "scenario": scenario,
        "error_type": error_type,
        "auth_success": auth_success,
    }


def scenario_for_minute(minute: int) -> str:
    # 0-29 normal, then incident windows.
    if 30 <= minute < 42:
        return "latency_spike"
    if 60 <= minute < 72:
        return "error_spike"
    if 90 <= minute < 102:
        return "auth_abuse"
    if 120 <= minute < 132:
        return "worker_backlog"
    return "normal"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/synthetic_logs.jsonl")
    parser.add_argument("--minutes", type=int, default=150)
    parser.add_argument("--events-per-minute", type=int, default=80)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    random.seed(args.seed)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    start = datetime(2026, 4, 29, 12, 0, tzinfo=timezone.utc)
    with output.open("w", encoding="utf-8") as f:
        for minute in range(args.minutes):
            scenario = scenario_for_minute(minute)
            for _ in range(args.events_per_minute):
                ts = start + timedelta(minutes=minute, seconds=random.randint(0, 59), milliseconds=random.randint(0, 999))
                event = generate_event(ts, scenario)
                f.write(json.dumps(event, separators=(",", ":")) + "\n")

    print(f"Wrote {args.minutes * args.events_per_minute} events to {output}")


if __name__ == "__main__":
    main()
