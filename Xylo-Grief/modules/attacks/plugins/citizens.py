#!/usr/bin/env python3
"""Citizens / Sentinel NPC intel + abuse probes."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List

log = logging.getLogger("xylo.plugins.citizens")


class CitizensAbuse:
    def __init__(self, protocol_client: Any):
        self.client = protocol_client
        self.npcs: List[Dict[str, Any]] = []

    async def run(self) -> Dict[str, Any]:
        await self._list_npcs()
        sentinel = await self._sentinel_probe()
        return {"npcs": self.npcs, "sentinel": sentinel}

    async def _list_npcs(self) -> None:
        for cmd in ["/npc list", "/npc select", "/citizens list"]:
            try:
                resp = await self.client.chat_and_wait(cmd, timeout=2.0)
                if resp:
                    self.npcs.append({"cmd": cmd, "output": resp[:400]})
            except Exception:
                pass
            await asyncio.sleep(0.1)

    async def _sentinel_probe(self) -> Dict[str, Any]:
        results = {}
        for cmd in ["/sentinel", "/sentinel target", "/sentinel ignore"]:
            try:
                resp = await self.client.chat_and_wait(cmd, timeout=1.5)
                results[cmd] = (resp or "")[:150]
            except Exception as e:
                results[cmd] = str(e)
        return results
