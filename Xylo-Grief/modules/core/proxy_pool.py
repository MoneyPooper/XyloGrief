#!/usr/bin/env python3
"""Simple proxy pool loader."""

from __future__ import annotations

from pathlib import Path
from typing import List


class ProxyPool:
    def __init__(self, path: Path | None = None):
        self.proxies: List[str] = []
        if path and path.exists():
            self.proxies = [
                ln.strip()
                for ln in path.read_text().splitlines()
                if ln.strip() and not ln.strip().startswith("#")
            ]

    def next(self) -> str | None:
        if not self.proxies:
            return None
        p = self.proxies.pop(0)
        self.proxies.append(p)
        return p

    def __len__(self) -> int:
        return len(self.proxies)
