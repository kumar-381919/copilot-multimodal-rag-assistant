import time
from collections import defaultdict

# Simple per-key rate limiter: max N calls per window seconds
_calls = defaultdict(list)


def allow(key: str, max_calls: int = 5, window: int = 60) -> bool:
    now = time.time()
    calls = _calls[key]
    # remove expired
    while calls and calls[0] <= now - window:
        calls.pop(0)
    if len(calls) >= max_calls:
        return False
    calls.append(now)
    return True
