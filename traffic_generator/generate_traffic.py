import argparse
import random
import time

import httpx


def send_request(client: httpx.Client, base_url: str, scenario: str) -> None:
    endpoint = random.choice(["search", "login", "order", "checkout"])
    headers = {"x-scenario": scenario}

    try:
        if endpoint == "search":
            client.get(f"{base_url}/api/search", params={"q": random.choice(["alpha", "beta", "gamma"])}, headers=headers)
        elif endpoint == "login":
            password = "wrong-password" if scenario == "auth_abuse" or random.random() < 0.08 else "correct-horse"
            client.post(
                f"{base_url}/api/login",
                json={"username": f"user-{random.randint(1, 50)}", "password": password},
                headers=headers,
            )
        elif endpoint == "order":
            client.get(f"{base_url}/api/orders/{random.randint(1, 9999)}", headers=headers)
        else:
            client.post(f"{base_url}/api/checkout", headers=headers)
    except httpx.HTTPError:
        pass


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--scenario", choices=["normal", "latency_spike", "error_spike", "auth_abuse"], default="normal")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--sleep", type=float, default=0.05)
    args = parser.parse_args()

    with httpx.Client(timeout=2.5) as client:
        for _ in range(args.requests):
            send_request(client, args.base_url, args.scenario)
            time.sleep(args.sleep)


if __name__ == "__main__":
    main()
