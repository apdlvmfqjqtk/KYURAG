"""공개 서버 한 프로세스에서 모델 호출을 제한하고 같은 날 검증한 답을 재사용한다."""

import hashlib
import math
import time
from collections import deque
from threading import Lock


class PublicGenerator:
    def __init__(self, max_minute=8, max_day=90):
        self.max_minute = max_minute
        self.max_day = max_day
        self.calls = deque()
        self.cache = {}
        self.day = None
        self.lock = Lock()

    def bind(self, generate):
        def ask(question, hits, day):
            key = hashlib.sha256(
                repr((question, [d["id"] for d in hits])).encode()
            ).digest()
            with self.lock:
                now = time.monotonic()
                if self.day != day:
                    self.cache.clear()
                    self.day = day
                if key in self.cache:
                    return {**self.cache[key], "cached": True}
                while self.calls and now - self.calls[0] >= 86400:
                    self.calls.popleft()
                if len(self.calls) >= self.max_day:
                    return {"fallback": "daily_quota"}
                if len(self.calls) >= self.max_minute:
                    wait = self.calls[-self.max_minute] + 60 - now
                    if wait > 0:
                        return {"fallback": "quota", "retry_after": math.ceil(wait)}
                self.calls.append(now)
            result = generate(question, hits, day)
            if result.get("mode") == "groq":
                with self.lock:
                    if day == self.day:
                        self.cache[key] = result
            return result

        return ask
