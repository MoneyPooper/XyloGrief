#!/usr/bin/env python3
"""Plugin presence detection via tab-complete, plugin messages, and command probes."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List, Set

log = logging.getLogger("xylo.plugins.detector")

KNOWN_MAP = {
    "authme": "authme",
    "loginsecurity": "authme",
    "nlogin": "authme",
    "luckperms": "luckperms",
    "lp": "luckperms",
    "essentials": "essentials",
    "essentialsx": "essentials",
    "cmi": "essentials",
    "worldguard": "worldguard",
    "plotsquared": "worldguard",
    "coreprotect": "coreprotect",
    "skript": "skript",
    "vault": "vault",
    "clearlag": "clearlag",
    "lagassist": "clearlag",
    "citizens": "citizens",
    "sentinel": "citizens",
    "dynmap": "dynmap",
    "bluemap": "dynmap",
    "livemap": "dynmap",
}


class PluginDetector:
    def __init__(self, protocol_client: Any):
        self.client = protocol_client
        self.found: Dict[str, Dict[str, Any]] = {}

    async def run(self) -> Dict[str, Any]:
        commands = await self._tab_complete()
        plugin_channels = await self._plugin_channels()
        version_cmds = await self._version_commands()
        self._map_plugins(commands, plugin_channels, version_cmds)
        return {
            "plugins": self.found,
            "commands_seen": sorted(commands),
            "plugin_channels": sorted(plugin_channels),
        }

    async def _tab_complete(self) -> Set[str]:
        results: Set[str] = set()
        for prefix in ["", "/", "a", "b", "c", "e", "l", "p", "s", "w", "co", "lp", "sk", "rg"]:
            try:
                completions = await self.client.tab_complete(prefix)
                for c in completions or []:
                    results.add(c.lstrip("/").split(" ")[0].lower())
            except Exception as e:
                log.debug("tab_complete %s: %s", prefix, e)
            await asyncio.sleep(0.05)
        return results

    async def _plugin_channels(self) -> Set[str]:
        channels: Set[str] = set()
        try:
            raw = await self.client.list_plugin_channels()
            for ch in raw or []:
                channels.add(ch.lower())
        except Exception as e:
            log.debug("plugin channels: %s", e)
        return channels

    async def _version_commands(self) -> List[str]:
        out: List[str] = []
        for cmd in ["/plugins", "/pl", "/version", "/ver", "/bukkit:version"]:
            try:
                resp = await self.client.chat_and_wait(cmd, timeout=2.0)
                if resp:
                    out.append(resp)
            except Exception:
                pass
            await asyncio.sleep(0.1)
        return out

    def _map_plugins(
        self,
        commands: Set[str],
        channels: Set[str],
        version_out: List[str],
    ) -> None:
        blob = " ".join(version_out).lower()
        for name, module in KNOWN_MAP.items():
            hit = False
            version_hint = None
            cmds_avail: List[str] = []
            if name in commands or any(name in c for c in commands):
                hit = True
                cmds_avail = [c for c in commands if name in c or c.startswith(name[:2])]
            if any(name in ch for ch in channels):
                hit = True
            if name in blob:
                hit = True
                for token in blob.split():
                    if token.count(".") >= 1 and any(ch.isdigit() for ch in token):
                        version_hint = token.strip(",[]()")
                        break
            if hit:
                self.found[module] = {
                    "version_hint": version_hint,
                    "commands_available": sorted(set(cmds_avail)),
                    "exploit_modules_available": [module],
                }
