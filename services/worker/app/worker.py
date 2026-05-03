import json
import os
import random
import time
from datetime import datetime, timezone

SERVICE_NAME = os.getenv("SERVICE_NAME", "worker-service")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def emit_job_log(job_id: int, scenario: str, duration_ms: float, status: str) -> None:
    event = {
        "timestamp": now_iso(),
        "service": SERVICE_NAME,
        "endpoint": "background_job",
        "method": "WORKER",
        "status_code": 200 if status == "success" else 500,
        "duration_ms": round(duration_ms, 2),
        "user_id": None,
        "scenario": scenario,
        "error_type": None if status == "success" else "JobFailure",
        "auth_success": None,
    }
    print(json.dumps(event, separators=(",", ":")), flush=True)


def main() -> None:
    job_id = 0
    while True:
        job_id += 1
        scenario = "normal"
        duration_ms = random.uniform(20, 120)
        status = "success"
        if random.random() < 0.03:
            duration_ms = random.uniform(600, 1300)
            scenario = "worker_backlog"
        if random.random() < 0.01:
            status = "failure"
        time.sleep(duration_ms / 1000.0)
        emit_job_log(job_id, scenario, duration_ms, status)


if __name__ == "__main__":
    main()
