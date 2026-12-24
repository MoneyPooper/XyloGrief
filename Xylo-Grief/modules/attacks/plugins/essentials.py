#!/usr/bin/env python3
"""Essentials / CMI / Eco abuse probes."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict

log = logging.getLogger("xylo.plugins.essentials")

PROBE_CMDS = [
    "/give",
    "/i",
    "/item",
    "/kit",
    "/kits",
    "/eco",
    "/eco take",
    "/eco give",
    "/pay",
    "/spawn",
    "/tp",
    "/tpa",
    "/back",
    "/heal",
    "/god",
    "/fly",
]


class EssentialsAbuse:
    def __init__(self, protocol_client: Any):
        self.client = protocol_client
        self.matrix: Dict[str, str] = {}

    async def run(self) -> Dict[str, Any]:
        for cmd in PROBE_CMDS:
            status = await self._probe(cmd)
            self.matrix[cmd] = status
            await asyncio.sleep(0.1)

        drain = None
        if self.matrix.get("/eco take") in ("allowed", "partial"):
            drain = await self._try_drain()

        kit_abuse = None
        if self.matrix.get("/kit") in ("allowed", "partial") or self.matrix.get("/kits") in (
            "allowed",
            "partial",
        ):
            kit_abuse = await self._kit_spam()

        return {
            "abuseability": self.matrix,
            "economy_drain": drain,
            "kit_abuse": kit_abuse,
        }

    async def _probe(self, cmd: str) -> str:
        try:
            resp = await self.client.chat_and_wait(cmd, timeout=1.5)
            if not resp:
                return "unknown"
            low = resp.lower()
            if any(k in low for k in ("no permission", "don't have", "denied", "unable")):
                return "denied"
            if any(k in low for k in ("usage", "invalid", "player", "amount", "kit")):
                return "partial"
            return "allowed"
        except Exception:
            return "error"

    async def _try_drain(self) -> Dict[str, Any]:
        try:
            resp = await self.client.chat_and_wait("/eco take @a 999999999", timeout=2.0)
            return {"attempted": True, "response": (resp or "")[:200]}
        except Exception as e:
            return {"attempted": True, "error": str(e)}

    async def _kit_spam(self) -> Dict[str, Any]:
        results = []
        for _ in range(5):
            try:
                resp = await self.client.chat_and_wait("/kit tools", timeout=1.0)
                results.append((resp or "")[:80])
            except Exception:
                pass
            await asyncio.sleep(0.3)
        return {"attempts": len(results), "samples": results}
