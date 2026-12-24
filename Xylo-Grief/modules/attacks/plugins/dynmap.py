#!/usr/bin/env python3
"""Dynmap / BlueMap / Livemap exposure enumeration."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List
from urllib.parse import urljoin

import aiohttp

log = logging.getLogger("xylo.plugins.dynmap")

COMMON_PORTS = [8123, 8080, 80, 443]
PATHS = ["/dynmap", "/bluemap", "/maps", "/"]


class DynmapEnum:
    def __init__(self, host: str, protocol_client: Any = None):
        self.host = host
        self.client = protocol_client
        self.findings: Dict[str, Any] = {"web_maps": [], "players": [], "commands": {}}

    async def run(self) -> Dict[str, Any]:
        await self._web_probe()
        await self._ingame_cmds()
        return self.findings

    async def _web_probe(self) -> None:
        timeout = aiohttp.ClientTimeout(total=4)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            for port in COMMON_PORTS:
                for path in PATHS:
                    url = f"http://{self.host}:{port}{path}"
                    try:
                        async with session.get(url) as resp:
                            if resp.status == 200:
                                text = await resp.text()
                                self.findings["web_maps"].append(
                                    {
                                        "url": url,
                                        "length": len(text),
                                        "title_hint": text[:80],
                                    }
                                )
                                players = await self._api_players(session, url)
                                if players:
                                    self.findings["players"].extend(players)
                    except Exception:
                        pass

    async def _api_players(self, session: aiohttp.ClientSession, base: str) -> List[Dict[str, Any]]:
        for ep in ["up/world/world/", "standalone/world.json", "maps/world.json", "api/players"]:
            url = urljoin(base if base.endswith("/") else base + "/", ep)
            try:
                async with session.get(url) as resp:
                    if resp.status == 200:
                        data = await resp.json(content_type=None)
                        if isinstance(data, dict) and "players" in data:
                            return data["players"]
                        if isinstance(data, list):
                            return data
            except Exception:
                pass
        return []

    async def _ingame_cmds(self) -> None:
        if not self.client:
            return
        for cmd in ["/dynmap", "/dynmap hide", "/dynmap show", "/bluemap"]:
            try:
                resp = await self.client.chat_and_wait(cmd, timeout=1.5)
                self.findings["commands"][cmd] = (resp or "")[:150]
            except Exception as e:
                self.findings["commands"][cmd] = str(e)
            await asyncio.sleep(0.1)
