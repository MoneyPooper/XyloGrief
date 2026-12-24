#!/usr/bin/env python3
"""Vault / economy plugin abuse probes."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict

log = logging.getLogger("xylo.plugins.vault")


class VaultAbuse:
    def __init__(self, protocol_client: Any):
        self.client = protocol_client

    async def run(self) -> Dict[str, Any]:
        provider = await self._detect_provider()
        eco = await self._eco_probe()
        shop = await self._shop_probe()
        return {
            "provider": provider,
            "economy": eco,
            "shop": shop,
        }

    async def _detect_provider(self) -> str:
        for cmd in ["/eco", "/balance", "/bal", "/money"]:
            try:
                resp = await self.client.chat_and_wait(cmd, timeout=1.5)
                if resp:
                    return (resp or "")[:120]
            except Exception:
                pass
        return "unknown"

    async def _eco_probe(self) -> Dict[str, Any]:
        results = {}
        for cmd in ["/eco give @s 1", "/eco take @s 1", "/eco set @s 0"]:
            try:
                resp = await self.client.chat_and_wait(cmd, timeout=1.5)
                results[cmd] = (resp or "")[:150]
            except Exception as e:
                results[cmd] = str(e)
            await asyncio.sleep(0.1)
        return results

    async def _shop_probe(self) -> Dict[str, Any]:
        results = {}
        for cmd in ["/shop", "/buy", "/sell"]:
            try:
                resp = await self.client.chat_and_wait(cmd, timeout=1.5)
                results[cmd] = (resp or "")[:150]
            except Exception as e:
                results[cmd] = str(e)
        return results
