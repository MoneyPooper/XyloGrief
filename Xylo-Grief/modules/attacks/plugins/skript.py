#!/usr/bin/env python3
"""Skript injection probes (eval / effect / reload)."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List

log = logging.getLogger("xylo.plugins.skript")


class SkriptInjection:
    def __init__(self, protocol_client: Any):
        self.client = protocol_client
        self.results: List[Dict[str, Any]] = []

    async def run(self) -> Dict[str, Any]:
        present = await self._detect()
        if not present:
            return {"skript_present": False, "results": []}

        for cmd in ["/sk", "/skript", "/sk reload", "/sk effect", "/sk eval"]:
            try:
                resp = await self.client.chat_and_wait(cmd, timeout=2.0)
                self.results.append({"cmd": cmd, "response": (resp or "")[:200]})
            except Exception as e:
                self.results.append({"cmd": cmd, "error": str(e)})
            await asyncio.sleep(0.15)

        test = await self._minimal_eval()
        return {
            "skript_present": True,
            "evaluator_accessible": any(
                "usage" in (r.get("response") or "").lower()
                or "effect" in (r.get("response") or "").lower()
                for r in self.results
            ),
            "results": self.results,
            "minimal_eval": test,
        }

    async def _detect(self) -> bool:
        try:
            resp = await self.client.chat_and_wait("/sk", timeout=1.5)
            if resp and "skript" in resp.lower():
                return True
        except Exception:
            pass
        return False

    async def _minimal_eval(self) -> Dict[str, Any]:
        probe = 'send "xylo-probe" to console'
        try:
            resp = await self.client.chat_and_wait(f"/sk effect {probe}", timeout=2.0)
            return {"attempted": True, "response": (resp or "")[:200]}
        except Exception as e:
            return {"attempted": True, "error": str(e)}
