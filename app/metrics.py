import time
from typing import Callable, Any


def timed_call(fn: Callable[..., dict], *args: Any, **kwargs: Any) -> dict:
    start = time.perf_counter()
    result = fn(*args, **kwargs)
    result["latency_ms"] = round((time.perf_counter() - start) * 1000, 3)
    return result
