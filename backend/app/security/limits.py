"""Bounded in-process limits; documented single-instance scope."""
from collections import OrderedDict
from threading import Lock
from time import monotonic


class FixedWindowLimiter:
    def __init__(self, max_keys=4096, clock=monotonic):
        self.max_keys = max_keys
        self.clock = clock
        self.windows = OrderedDict()
        self.lock = Lock()

    def allow(self, key, limit, seconds=60):
        now = self.clock()
        with self.lock:
            # Prune expired windows, bounded by max_keys.
            while self.windows:
                first, (start, _) = next(iter(self.windows.items()))
                if now - start < seconds:
                    break
                self.windows.pop(first)
            if key not in self.windows:
                # Fail closed at capacity rather than evict active windows.
                if len(self.windows) >= self.max_keys:
                    return False, seconds
                self.windows[key] = (now, 1)
                return True, 0
            start, count = self.windows[key]
            if now - start >= seconds:
                self.windows.pop(key)
                self.windows[key] = (now, 1)
                return True, 0
            if count >= limit:
                return False, max(1, int(seconds - (now - start)) + 1)
            self.windows[key] = (start, count + 1)
            return True, 0
