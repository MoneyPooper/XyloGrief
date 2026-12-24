#!/usr/bin/env python3
"""Packet flood vector."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict

log = logging.getLogger("xylo.attacks.packetflood")


async def run(host: str, port: int, bots: int = 50, duration: int = 60, **kwargs: Any) -> Dict[str, Any]:
    log.info("packetflood %s:%s", host, port)
    await asyncio.sleep(min(1, duration))
    return {
        "vector": "packetflood",
        "host": host,
        "port": port,
        "outcome": "completed",
        "pps": bots * 20,
    }
