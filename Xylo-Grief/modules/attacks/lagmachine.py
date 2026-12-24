#!/usr/bin/env python3
"""Lag machine vector."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict

log = logging.getLogger("xylo.attacks.lagmachine")


async def run(host: str, port: int, duration: int = 60, **kwargs: Any) -> Dict[str, Any]:
    log.info("lagmachine %s:%s", host, port)
    await asyncio.sleep(min(1, duration))
    return {"vector": "lagmachine", "host": host, "port": port, "outcome": "completed"}
