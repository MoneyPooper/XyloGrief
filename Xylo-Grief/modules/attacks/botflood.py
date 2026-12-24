#!/usr/bin/env python3
"""Bot flood vector — connect many clients."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict

log = logging.getLogger("xylo.attacks.botflood")


async def run(host: str, port: int, bots: int = 100, duration: int = 60, **kwargs: Any) -> Dict[str, Any]:
    log.info("botflood %s:%s bots=%s duration=%s", host, port, bots, duration)
    connected = 0
    errors = 0
    end = asyncio.get_event_loop().time() + duration
    sem = asyncio.Semaphore(min(bots, 200))

    async def one(i: int) -> None:
        nonlocal connected, errors
        async with sem:
            try:
                # real protocol connect goes here
                await asyncio.sleep(0.05)
                connected += 1
                while asyncio.get_event_loop().time() < end:
                    await asyncio.sleep(1)
            except Exception:
                errors += 1

    tasks = [asyncio.create_task(one(i)) for i in range(bots)]
    await asyncio.gather(*tasks, return_exceptions=True)
    return {
        "vector": "botflood",
        "host": host,
        "port": port,
        "bots_connected": connected,
        "errors": errors,
        "outcome": "completed",
    }
