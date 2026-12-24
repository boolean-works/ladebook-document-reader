"""Per-address sliding-window limits, kept in memory. On serverless that's per
instance rather than global — enough to stop one visitor hammering the
service, and documented as such."""

import time
from collections import defaultdict, deque

_hits: dict[str, deque[float]] = defaultdict(deque)


def take(key: str, limit: int, window_s: float) -> bool:
    now = time.monotonic()
    q = _hits[key]
    while q and now - q[0] >= window_s:
        q.popleft()
    if len(q) >= limit:
        return False
    q.append(now)
    return True


def client_ip(forwarded: str | None, real: str | None) -> str:
    if forwarded:
        return forwarded.split(",")[0].strip()
    return real or "unknown"
