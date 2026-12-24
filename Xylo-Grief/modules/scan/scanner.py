#!/usr/bin/env python3
"""Basic host/port scanner using mcstatus when available."""

from __future__ import annotations

import asyncio
from typing import Any, Dict, List


async def scan_host(host: str, ports: List[int]) -> Dict[str, Any]:
    results = []
    for port in ports:
        entry: Dict[str, Any] = {"host": host, "port": port, "online": False}
        try:
            from mcstatus import JavaServer

            server = JavaServer(host, port)
            status = await asyncio.wait_for(server.async_status(), timeout=3.0)
            entry["online"] = True
            entry["version"] = getattr(status.version, "name", None)
            entry["players"] = getattr(status.players, "online", None)
            entry["latency"] = getattr(status, "latency", None)
        except Exception as e:
            entry["error"] = str(e)
        results.append(entry)
    return {"host": host, "results": results}
