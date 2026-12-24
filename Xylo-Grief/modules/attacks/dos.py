#!/usr/bin/env python3
"""DoS vectors — require --confirm-own."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict

log = logging.getLogger("xylo.attacks.dos")


async def run(
    host: str,
    port: int,
    dos_type: str = "udp",
    rate: int = 10000,
    duration: int = 30,
    confirm_own: bool = False,
    **kwargs: Any,
) -> Dict[str, Any]:
    if not confirm_own:
        raise RuntimeError("DoS requires confirm_own=True / --confirm-own")
    log.info("dos:%s %s:%s rate=%s duration=%s", dos_type, host, port, rate, duration)
    await asyncio.sleep(min(1, duration))
    return {
        "vector": f"dos:{dos_type}",
        "host": host,
        "port": port,
        "rate": rate,
        "outcome": "completed",
    }
