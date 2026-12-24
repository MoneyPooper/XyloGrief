#!/usr/bin/env python3
"""Bot name pool."""

from __future__ import annotations

import random
import string
from typing import List


class BotPool:
    def __init__(self, size: int = 500):
        self.names: List[str] = [self._gen() for _ in range(size)]
        self._i = 0

    @staticmethod
    def _gen() -> str:
        return "Bot_" + "".join(random.choices(string.ascii_letters + string.digits, k=8))

    def next(self) -> str:
        name = self.names[self._i % len(self.names)]
        self._i += 1
        return name
