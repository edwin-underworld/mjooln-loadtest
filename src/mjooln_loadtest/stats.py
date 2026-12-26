"""Timing collection and summaries."""

import time
from array import array
from contextlib import contextmanager


class Timings:
    """Durations of one operation, in seconds."""

    def __init__(self, name: str):
        self.name = name
        self.values = array("d")

    @contextmanager
    def time(self):
        start = time.perf_counter()
        try:
            yield
        finally:
            self.values.append(time.perf_counter() - start)

    def add(self, seconds: float) -> None:
        self.values.append(seconds)

    def summary(self) -> dict:
        v = sorted(self.values)
        n = len(v)
        if not n:
            return {"op": self.name, "n": 0}

        def pct(p: float) -> float:
            return v[min(n - 1, int(p * n))]

        total = sum(v)
        return {
            "op": self.name,
            "n": n,
            "total_s": round(total, 3),
            "mean_us": round(total / n * 1e6, 1),
            "p50_us": round(pct(0.50) * 1e6, 1),
            "p90_us": round(pct(0.90) * 1e6, 1),
            "p99_us": round(pct(0.99) * 1e6, 1),
            "max_us": round(v[-1] * 1e6, 1),
        }


def table(rows: list[dict]) -> str:
    """A Markdown table of *rows* (dicts with the same keys)."""
    if not rows:
        return ""
    keys = list(rows[0])
    for r in rows[1:]:
        keys += [k for k in r if k not in keys]
    out = ["| " + " | ".join(keys) + " |", "|" + "---|" * len(keys)]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(k, "")) for k in keys) + " |")
    return "\n".join(out)


def csv(rows: list[dict]) -> str:
    if not rows:
        return ""
    keys = list(rows[0])
    for r in rows[1:]:
        keys += [k for k in r if k not in keys]
    lines = [",".join(keys)]
    for r in rows:
        lines.append(",".join(str(r.get(k, "")) for k in keys))
    return "\n".join(lines) + "\n"
