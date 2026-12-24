#!/usr/bin/env python3
"""WorldGuard / PlotSquared region bypass probes."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict

log = logging.getLogger("xylo.plugins.worldguard")


class WorldGuardBypass:
    def __init__(self, protocol_client: Any, grief_enabled: bool = False):
        self.client = protocol_client
        self.grief_enabled = grief_enabled
        self.report: Dict[str, Any] = {"regions": [], "bypassable": [], "flags": {}}

    async def run(self) -> Dict[str, Any]:
        await self._list_regions()
        await self._flag_probe()
        await self._edge_probe()
        return self.report

    async def _list_regions(self) -> None:
        for cmd in ["/rg list", "/rg info", "/plot list", "/plots info"]:
            try:
                resp = await self.client.chat_and_wait(cmd, timeout=2.0)
                if resp:
                    self.report["regions"].append({"cmd": cmd, "output": resp[:400]})
            except Exception:
                pass
            await asyncio.sleep(0.1)

    async def _flag_probe(self) -> None:
        for flag in ["build", "pvp", "use", "chest-access", "interact"]:
            try:
                resp = await self.client.chat_and_wait(f"/rg flag __global__ {flag}", timeout=1.5)
                if resp:
                    self.report["flags"][flag] = resp[:150]
            except Exception:
                pass

    async def _edge_probe(self) -> None:
        try:
            pos = await self.client.get_position()
            if not pos:
                return
            x, y, z = pos
            for dx, dz in [(1, 0), (-1, 0), (0, 1), (0, -1), (2, 2)]:
                ok = await self.client.try_place_block(x + dx, y, z + dz)
                if ok:
                    self.report["bypassable"].append({"pos": [x + dx, y, z + dz], "action": "place"})
                    if self.grief_enabled:
                        await self.client.try_break_block(x + dx, y, z + dz)
                await asyncio.sleep(0.05)
        except Exception as e:
            log.debug("edge probe: %s", e)
