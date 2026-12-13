import time

from app.config import cfg


class Circuit:
    def __init__(self):
        self.failures = 0
        self.until = 0
        self.probe = False

    @property
    def state(self):
        if not self.until:
            return "closed"
        return "open" if time.monotonic() < self.until else "half-open"

    def enter(self):
        if self.state == "open" or self.probe:
            return False
        self.probe = self.state == "half-open"
        return True

    def finish(self, ok):
        if ok:
            self.failures = self.until = 0
        else:
            self.failures += 1
            if self.failures >= cfg.trip:
                self.until = time.monotonic() + cfg.cooldown
        self.probe = False
