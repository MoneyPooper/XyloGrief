#!/usr/bin/env python3
"""Target selection, timing, wave / parallel / sequential scheduling."""

from __future__ import annotations

import asyncio
import logging
import random
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

log = logging.getLogger("xylo.broadcast.scheduler")


class TargetState(str, Enum):
    PENDING = "pending"
    LAUNCHING = "launching"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Scheduler:
    def __init__(
        self,
        targets: List[Dict[str, Any]],
        mode: str = "parallel",
        parallel: int = 5,
        wave_size: int = 10,
        wave_cooldown_s: float = 30.0,
        stagger_s: float = 1.0,
        retries: int = 1,
    ):
        self.targets = [{**t, "_state": TargetState.PENDING, "_attempts": 0} for t in targets]
        self.mode = mode
        self.parallel = parallel
        self.wave_size = wave_size
        self.wave_cooldown_s = wave_cooldown_s
        self.stagger_s = stagger_s
        self.retries = retries

    def pending(self) -> List[Dict[str, Any]]:
        return [t for t in self.targets if t["_state"] == TargetState.PENDING]

    def active_count(self) -> int:
        return sum(
            1 for t in self.targets if t["_state"] in (TargetState.LAUNCHING, TargetState.RUNNING)
        )

    def summary(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for t in self.targets:
            counts[t["_state"]] = counts.get(t["_state"], 0) + 1
        return counts

    async def run(self, launch_cb: Callable, on_done: Optional[Callable] = None) -> None:
        if self.mode == "sequential":
            await self._sequential(launch_cb, on_done)
        elif self.mode == "wave":
            await self._wave(launch_cb, on_done)
        else:
            await self._parallel(launch_cb, on_done)

    async def _sequential(self, launch_cb: Callable, on_done: Optional[Callable]) -> None:
        for t in self.targets:
            if t["_state"] != TargetState.PENDING:
                continue
            await self._launch_one(t, launch_cb, on_done)
            await asyncio.sleep(self.stagger_s)

    async def _parallel(self, launch_cb: Callable, on_done: Optional[Callable]) -> None:
        sem = asyncio.Semaphore(self.parallel)

        async def worker(t: Dict[str, Any]) -> None:
            async with sem:
                await asyncio.sleep(random.uniform(0, self.stagger_s))
                await self._launch_one(t, launch_cb, on_done)

        await asyncio.gather(
            *(worker(t) for t in self.targets if t["_state"] == TargetState.PENDING)
        )

    async def _wave(self, launch_cb: Callable, on_done: Optional[Callable]) -> None:
        queue = [t for t in self.targets if t["_state"] == TargetState.PENDING]
        while queue:
            batch = queue[: self.wave_size]
            queue = queue[self.wave_size :]
            await asyncio.gather(*(self._launch_one(t, launch_cb, on_done) for t in batch))
            if queue:
                await asyncio.sleep(self.wave_cooldown_s)

    async def _launch_one(
        self, t: Dict[str, Any], launch_cb: Callable, on_done: Optional[Callable]
    ) -> None:
        t["_state"] = TargetState.LAUNCHING
        t["_attempts"] += 1
        try:
            t["_state"] = TargetState.RUNNING
            result = await launch_cb(t)
            t["_result"] = result
            t["_state"] = TargetState.COMPLETED
        except Exception as e:
            log.warning("target %s:%s failed: %s", t["host"], t["port"], e)
            t["_error"] = str(e)
            if t["_attempts"] <= self.retries:
                t["_state"] = TargetState.PENDING
                await asyncio.sleep(2 ** t["_attempts"])
                await self._launch_one(t, launch_cb, on_done)
                return
            t["_state"] = TargetState.FAILED
        if on_done:
            await on_done(t)
