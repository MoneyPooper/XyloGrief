#!/usr/bin/env python3
"""Orchestrates N simultaneous attacks with shared pools and unified dashboard."""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.live import Live
from rich.table import Table

from .resource_budget import ResourceBudget
from .scheduler import Scheduler
from .target_list import TargetList
from .result_aggregator import ResultAggregator

log = logging.getLogger("xylo.broadcast.engine")
console = Console()


class BroadcastEngine:
    def __init__(
        self,
        targets: TargetList,
        vectors: List[str],
        bots_per_target: int = 100,
        duration: int = 60,
        mode: str = "parallel",
        parallel: int = 5,
        budget: Optional[ResourceBudget] = None,
        attack_launcher: Any = None,
    ):
        self.targets = targets
        self.vectors = vectors
        self.bots_per_target = bots_per_target
        self.duration = duration
        self.mode = mode
        self.parallel = parallel
        self.budget = budget or ResourceBudget()
        self.launcher = attack_launcher
        self.broadcast_id = str(uuid.uuid4())[:8]
        self.aggregator = ResultAggregator()
        self._stop = asyncio.Event()
        self._start = time.time()

    async def run(self) -> ResultAggregator:
        sched = Scheduler(
            self.targets.as_list(),
            mode=self.mode,
            parallel=self.parallel,
        )

        async def launch_cb(t: Dict[str, Any]) -> Dict[str, Any]:
            key = f"{t['host']}:{t['port']}"
            vecs = t.get("vectors") or self.vectors
            bots = self.bots_per_target
            ok = await self.budget.reserve(
                key, bots=bots, threads=bots // 2, mbps=5.0, pps=bots * 10
            )
            if not ok:
                raise RuntimeError("budget exhausted")
            try:
                if self._stop.is_set():
                    raise RuntimeError("global stop")
                if self.launcher:
                    result = await self.launcher(
                        host=t["host"],
                        port=t["port"],
                        vectors=vecs,
                        bots=bots,
                        duration=self.duration,
                    )
                else:
                    await asyncio.sleep(min(2, self.duration))
                    result = {
                        "host": t["host"],
                        "port": t["port"],
                        "vectors": vecs,
                        "outcome": "simulated",
                        "bots": bots,
                        "duration": self.duration,
                    }
                self.aggregator.add(result)
                return result
            finally:
                await self.budget.release(key)

        async def on_done(t: Dict[str, Any]) -> None:
            pass

        with Live(self._table(sched), console=console, refresh_per_second=2) as live:
            task = asyncio.create_task(sched.run(launch_cb, on_done))
            while not task.done():
                live.update(self._table(sched))
                if self.budget.runaway_check(self.budget._used_mbps * 2):
                    log.error("runaway bandwidth — aborting broadcast")
                    self._stop.set()
                    break
                await asyncio.sleep(0.5)
            await task

        self.aggregator.finalize(time.time() - self._start)
        return self.aggregator

    def _table(self, sched: Scheduler) -> Table:
        table = Table(title=f"Broadcast {self.broadcast_id}")
        table.add_column("Target")
        table.add_column("Status")
        table.add_column("Vectors")
        table.add_column("Weight")
        for t in sched.targets:
            table.add_row(
                f"{t['host']}:{t['port']}",
                str(t.get("_state", "?")),
                ",".join(t.get("vectors") or self.vectors),
                str(t.get("weight", 1.0)),
            )
        usage = self.budget.usage()
        table.caption = (
            f"bots={usage['bots']:.0%} threads={usage['threads']:.0%} "
            f"mbps={usage['mbps']:.0%} targets={usage['targets']:.0%}"
        )
        return table

    def request_stop(self) -> None:
        self._stop.set()
