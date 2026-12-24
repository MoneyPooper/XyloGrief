#!/usr/bin/env python3
"""Generic permission node / command usability matrix for the bot account."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, Set

log = logging.getLogger("xylo.plugins.permprobe")

SEED_COMMANDS = [
    "help",
    "list",
    "plugins",
    "pl",
    "version",
    "ver",
    "msg",
    "tell",
    "w",
    "tp",
    "tpa",
    "spawn",
    "home",
    "sethome",
    "warp",
    "warps",
    "kit",
    "kits",
    "give",
    "i",
    "gamemode",
    "gm",
    "fly",
    "god",
    "heal",
    "feed",
    "ban",
    "kick",
    "mute",
    "op",
    "deop",
    "stop",
    "reload",
    "lp",
    "rg",
    "co",
    "sk",
    "npc",
    "plot",
    "eco",
    "bal",
    "pay",
]


class PermissionProbe:
    def __init__(self, protocol_client: Any):
        self.client = protocol_client
        self.matrix: Dict[str, str] = {}

    async def run(self) -> Dict[str, Any]:
        discovered = await self._tab_all()
        all_cmds = sorted(set(SEED_COMMANDS) | discovered)
        for cmd in all_cmds:
            self.matrix[cmd] = await self._classify(cmd)
            await asyncio.sleep(0.05)
        return {
            "commands": self.matrix,
            "allowed": [c for c, s in self.matrix.items() if s == "allowed"],
            "denied": [c for c, s in self.matrix.items() if s == "denied"],
            "unknown": [c for c, s in self.matrix.items() if s == "unknown"],
        }

    async def _tab_all(self) -> Set[str]:
        found: Set[str] = set()
        for prefix in ["", "/"]:
            try:
                comps = await self.client.tab_complete(prefix)
                for c in comps or []:
                    found.add(c.lstrip("/").split(" ")[0].lower())
            except Exception:
                pass
        return found

    async def _classify(self, cmd: str) -> str:
        try:
            resp = await self.client.chat_and_wait(f"/{cmd}", timeout=1.2)
            if not resp:
                return "unknown"
            low = resp.lower()
            if any(k in low for k in ("no permission", "don't have", "denied", "lacking permission")):
                return "denied"
            if any(k in low for k in ("usage", "invalid", "player", "syntax")):
                return "allowed"
            return "allowed"
        except Exception:
            return "error"
