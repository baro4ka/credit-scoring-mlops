"""Locust load testing for Credit Scoring API.

Usage (headless, 100 users, 10/s spawn rate, 5 min):
    locust -f test_load.py --headless -u 100 -r 10 -t 300s

Usage (headless, 50 users, 5/s, 2 min):
    locust -f test_load.py --headless -u 50 -r 5 -t 120s

Usage (with UI, default http://127.0.0.1:8089):
    locust -f test_load.py
"""
from locust import HttpUser, task, between, events
import random
import time


def random_uci_payload():
    """Случайная заявка (23 сырых признака UCI)."""
    pay = lambda: random.randint(-2, 2)  # noqa: E731
    amt = lambda: random.randint(-5000, 500000)  # noqa: E731
    return {
        "LIMIT_BAL": random.randint(20000, 1000000),
        "AGE": random.randint(21, 69),
        "SEX": random.choice([1, 2]),
        "EDUCATION": random.randint(0, 6),
        "MARRIAGE": random.randint(0, 3),
        "PAY_0": pay(), "PAY_2": pay(), "PAY_3": pay(),
        "PAY_4": pay(), "PAY_5": pay(), "PAY_6": pay(),
        "BILL_AMT1": amt(), "BILL_AMT2": amt(), "BILL_AMT3": amt(),
        "BILL_AMT4": amt(), "BILL_AMT5": amt(), "BILL_AMT6": amt(),
        "PAY_AMT1": amt(), "PAY_AMT2": amt(), "PAY_AMT3": amt(),
        "PAY_AMT4": amt(), "PAY_AMT5": amt(), "PAY_AMT6": amt(),
    }


class CreditUser(HttpUser):
    host = "http://localhost:8000"
    wait_time = between(0.5, 2)

    @task(5)
    def predict(self):
        payload = random_uci_payload()
        with self.client.post("/predict", json=payload, catch_response=True) as response:
            if response.status_code != 200:
                response.failure(f"Unexpected status: {response.status_code}")
            else:
                data = response.json()
                if "default_probability" not in data or "class" not in data:
                    response.failure(f"Missing fields in response: {data}")

    @task(3)
    def health(self):
        with self.client.get("/health", catch_response=True) as response:
            if response.status_code != 200:
                response.failure(f"Health check failed: {response.status_code}")

    @task(1)
    def metrics(self):
        with self.client.get("/metrics", catch_response=True) as response:
            if response.status_code != 200:
                response.failure(f"Metrics endpoint failed: {response.status_code}")


@events.quitting.add_listener
def on_quitting(environment, **kwargs):
    stats = environment.stats
    duration = max(1, time.time() - stats.start_time)
    print("\n" + "=" * 70)
    print("LOAD TEST RESULTS")
    print("=" * 70)
    print(f"{'Endpoint':<20} | {'Reqs':>6} | {'Req/s':>8} | {'Avg (ms)':>10} | {'P50':>6} | {'P95':>6} | {'P99':>6} | {'Fail %':>7}")
    print("-" * 85)
    for name, s in stats.entries.items():
        label = f"{s.method} {s.name}"
        rps = s.request_count / duration
        p50 = int(s.total_response_times.percentile(50)) if s.total_response_times.count > 0 else 0
        p95 = int(s.total_response_times.percentile(95)) if s.total_response_times.count > 0 else 0
        p99 = int(s.total_response_times.percentile(99)) if s.total_response_times.count > 0 else 0
        print(f"{label:<20} | {s.request_count:>6} | {rps:>8.1f} | {s.avg_response_time:>10.1f} | "
              f"{p50:>6} | {p95:>6} | {p99:>6} | {s.fail_ratio * 100:>6.2f}%")
    print("-" * 85)
    total = stats.total
    rps = total.request_count / duration
    p50 = int(total.total_response_times.percentile(50)) if total.total_response_times.count > 0 else 0
    p95 = int(total.total_response_times.percentile(95)) if total.total_response_times.count > 0 else 0
    p99 = int(total.total_response_times.percentile(99)) if total.total_response_times.count > 0 else 0
    print(f"{'TOTAL':<20} | {total.request_count:>6} | {rps:>8.1f} | {total.avg_response_time:>10.1f} | "
          f"{p50:>6} | {p95:>6} | {p99:>6} | {total.fail_ratio * 100:>6.2f}%")
    print("=" * 70)
