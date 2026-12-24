#!/usr/bin/env python3
"""Minimal protocol client stub — wire real MC protocol here."""

from __future__ import annotations

import asyncio
from typing import Any, List, Optional, Tuple


class ProtocolClient:
    """Placeholder client interface used by plugin modules."""

    def __init__(self, host: str, port: int = 25565):
        self.host = host
        self.port = port
        self.connected = False

    async def connect(self) -> None:
        await asyncio.sleep(0.01)
        self.connected = True

    async def disconnect(self) -> None:
        self.connected = False

    async def tab_complete(self, prefix: str) -> List[str]:
        return []

    async def list_plugin_channels(self) -> List[str]:
        return []

    async def chat_and_wait(self, message: str, timeout: float = 2.0) -> Optional[str]:
        await asyncio.sleep(0.01)
        return None

    async def wait_chat(self, timeout: float = 3.0) -> Optional[str]:
        await asyncio.sleep(0.01)
        return None

    async def get_position(self) -> Optional[Tuple[int, int, int]]:
        return (0, 64, 0)

    async def try_place_block(self, x: int, y: int, z: int) -> bool:
        return False

    async def try_break_block(self, x: int, y: int, z: int) -> bool:
        return False
