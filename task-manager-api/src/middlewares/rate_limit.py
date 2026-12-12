"""Rate limit de tentativas de login falhas, por IP. Instância criada na composition root."""
import time
from collections import OrderedDict, deque
from functools import wraps

from flask import request

from models.errors import TooManyRequestsError, UnauthorizedError

MAX_TRACKED_CLIENTS = 10_000


class LoginRateLimiter:
    def __init__(self, max_attempts, window_seconds, clock=time.monotonic):
        self.max_attempts = max_attempts
        self.window = window_seconds
        self.clock = clock
        self._failures = OrderedDict()  # ip -> deque de timestamps de falha

    def _recent(self, key):
        now = self.clock()
        attempts = self._failures.get(key)
        while attempts and now - attempts[0] > self.window:
            attempts.popleft()
        return attempts

    def protect(self, fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            key = request.remote_addr or 'unknown'
            attempts = self._recent(key)
            if attempts and len(attempts) >= self.max_attempts:
                raise TooManyRequestsError('Muitas tentativas de login. Tente novamente mais tarde')
            try:
                result = fn(*args, **kwargs)
            except UnauthorizedError:
                self._record_failure(key)
                raise
            self._failures.pop(key, None)
            return result
        return wrapper

    def _record_failure(self, key):
        self._failures.setdefault(key, deque()).append(self.clock())
        self._failures.move_to_end(key)
        while len(self._failures) > MAX_TRACKED_CLIENTS:
            self._failures.popitem(last=False)
