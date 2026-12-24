#!/usr/bin/env python3
"""ClearLag / LagAssist counter-attack probes."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict

log = logging.getLogger("xylo.plugins.clearlag")


class ClearLagCounter:
    def __init__(self, protocol_client: Any):
        self.client = protocol_client

    async def run(self) -> Dict[str, Any]:
        detect = await self._detect()
        cmds = await self._command_probe()
        immune = await self._entity_immune_probe()
        return {
            "detected": detect,
            "commands": cmds,
            "immune_entities": immune,
        }

    async def _detect(self) -> bool:
        for cmd in ["/lagg", "/clearlag", "/clearlagg", "/lagassist"]:
            try:
                resp = await self.client.chat_and_wait(cmd, timeout=1.5)
                if resp and any(k in resp.lower() for k in ("clear", "lag", "entity", "item")):
                    return True
            except Exception:
                pass
        return False

    async def _command_probe(self) -> Dict[str, str]:
        out = {}
        for cmd in ["/lagg clear", "/lagg reload", "/clearlag area", "/lagassist toggle"]:
            try:
                resp = await self.client.chat_and_wait(cmd, timeout=1.5)
                out[cmd] = (resp or "")[:120]
            except Exception as e:
                out[cmd] = str(e)
            await asyncio.sleep(0.1)
        return out

    async def _entity_immune_probe(self) -> list:
        return ["named_entities", "shulker_boxed_items", "unloaded_chunk_entities"]
