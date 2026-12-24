#!/usr/bin/env python3
"""Shared config helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text())


DEFAULTS = {
    "max_bots": 2000,
    "max_duration_s": 600,
    "confirm_own_required": True,
    "default_port": 25565,
}
