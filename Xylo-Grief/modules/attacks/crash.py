#!/usr/bin/env python3
"""Crash probe vector."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict

log = logging.getLogger("xylo.attacks.crash")


async def run(host: str, port: int, duration: int = 30, **kwargs: Any) -> Dict[str, Any]:
    log.info("crash %s:%s", host, port)
    await asyncio.sleep(min(1, duration))
    return {"vector": "crash", "host": host, "port": port, "outcome": "completed"}
