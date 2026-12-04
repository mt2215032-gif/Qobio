"""Minimal in-process operational metrics (no user data)."""

import threading
from collections import defaultdict


class Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        self.requests: dict[str, int] = defaultdict(int)
        self.errors: dict[str, int] = defaultdict(int)
        self.latency_ms_total: dict[str, float] = defaultdict(float)
        self.counters: dict[str, int] = defaultdict(int)

    def observe_request(self, route: str, status: int, duration_ms: float) -> None:
        with self._lock:
            self.requests[route] += 1
            self.latency_ms_total[route] += duration_ms
            if status >= 500:
                self.errors[route] += 1

    def incr(self, name: str, value: int = 1) -> None:
        with self._lock:
            self.counters[name] += value

    def snapshot(self) -> dict:
        with self._lock:
            routes = {
                route: {
                    "requests": count,
                    "server_errors": self.errors.get(route, 0),
                    "avg_latency_ms": round(self.latency_ms_total[route] / count, 1),
                }
                for route, count in self.requests.items()
            }
            return {"routes": routes, "counters": dict(self.counters)}


metrics = Metrics()
