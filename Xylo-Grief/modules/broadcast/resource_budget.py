#!/usr/bin/env python3
"""Global bandwidth / thread / bot budgeting across concurrent attacks."""

from __future__ import annotations

import asyncio
import logging
from typing import Dict

log = logging.getLogger("xylo.broadcast.budget")


class ResourceBudget:
    def __init__(
        self,
        max_bots: int = 5000,
        max_threads: int = 2000,
        max_bandwidth_mbps: float = 200.0,
        max_pps: int = 500_000,
        max_targets: int = 50,
        per_target_pct: float = 0.4,
    ):
        self.max_bots = max_bots
        self.max_threads = max_threads
        self.max_bandwidth_mbps = max_bandwidth_mbps
        self.max_pps = max_pps
        self.max_targets = max_targets
        self.per_target_pct = per_target_pct
        self._used_bots = 0
        self._used_threads = 0
        self._used_mbps = 0.0
        self._used_pps = 0
        self._used_targets = 0
        self._lock = asyncio.Lock()
        self._reservations: Dict[str, Dict] = {}

    def usage(self) -> Dict[str, float]:
        return {
            "bots": self._used_bots / max(self.max_bots, 1),
            "threads": self._used_threads / max(self.max_threads, 1),
            "mbps": self._used_mbps / max(self.max_bandwidth_mbps, 1),
            "pps": self._used_pps / max(self.max_pps, 1),
            "targets": self._used_targets / max(self.max_targets, 1),
        }

    def warn_high(self) -> bool:
        return any(v >= 0.8 for v in self.usage().values())

    async def reserve(
        self,
        key: str,
        bots: int = 0,
        threads: int = 0,
        mbps: float = 0.0,
        pps: int = 0,
    ) -> bool:
        async with self._lock:
            if self._used_targets + 1 > self.max_targets:
                return False
            if bots > self.max_bots * self.per_target_pct:
                bots = int(self.max_bots * self.per_target_pct)
            if (
                self._used_bots + bots > self.max_bots
                or self._used_threads + threads > self.max_threads
                or self._used_mbps + mbps > self.max_bandwidth_mbps
                or self._used_pps + pps > self.max_pps
            ):
                return False
            self._used_bots += bots
            self._used_threads += threads
            self._used_mbps += mbps
            self._used_pps += pps
            self._used_targets += 1
            self._reservations[key] = {
                "bots": bots,
                "threads": threads,
                "mbps": mbps,
                "pps": pps,
            }
            if self.warn_high():
                log.warning("budget >= 80%% used: %s", self.usage())
            return True

    async def release(self, key: str) -> None:
        async with self._lock:
            res = self._reservations.pop(key, None)
            if not res:
                return
            self._used_bots -= res["bots"]
            self._used_threads -= res["threads"]
            self._used_mbps -= res["mbps"]
            self._used_pps -= res["pps"]
            self._used_targets = max(0, self._used_targets - 1)

    def runaway_check(self, current_mbps: float) -> bool:
        return current_mbps > self.max_bandwidth_mbps * 1.5
