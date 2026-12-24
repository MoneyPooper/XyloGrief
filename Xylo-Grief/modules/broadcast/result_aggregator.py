#!/usr/bin/env python3
"""Aggregate multi-target results, export JSON/CSV/SQLite."""

from __future__ import annotations

import csv
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List


class ResultAggregator:
    def __init__(self):
        self.results: List[Dict[str, Any]] = []
        self.duration_s: float = 0.0
        self.stats: Dict[str, Any] = {}

    def add(self, result: Dict[str, Any]) -> None:
        self.results.append(result)

    def finalize(self, duration_s: float) -> None:
        self.duration_s = duration_s
        outcomes = Counter(r.get("outcome", "unknown") for r in self.results)
        vector_hits: Dict[str, int] = defaultdict(int)
        for r in self.results:
            for v in r.get("vectors", []):
                if r.get("outcome") in ("down", "crashed", "disconnected", "success"):
                    vector_hits[v] += 1
        self.stats = {
            "total_targets": len(self.results),
            "outcomes": dict(outcomes),
            "vector_effectiveness": dict(vector_hits),
            "duration_s": duration_s,
            "success_rate": outcomes.get("down", 0) + outcomes.get("crashed", 0),
        }

    def to_json(self, path: Path) -> None:
        path.write_text(json.dumps({"stats": self.stats, "results": self.results}, indent=2))

    def to_csv(self, path: Path) -> None:
        if not self.results:
            return
        keys = sorted({k for r in self.results for k in r.keys()})
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            for r in self.results:
                w.writerow({k: r.get(k) for k in keys})

    def to_sqlite(self, path: Path) -> None:
        conn = sqlite3.connect(path)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS broadcast_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                host TEXT,
                port INTEGER,
                vectors TEXT,
                outcome TEXT,
                bots INTEGER,
                duration INTEGER,
                raw TEXT
            )
            """
        )
        for r in self.results:
            conn.execute(
                "INSERT INTO broadcast_history (host, port, vectors, outcome, bots, duration, raw) VALUES (?,?,?,?,?,?,?)",
                (
                    r.get("host"),
                    r.get("port"),
                    ",".join(r.get("vectors", [])),
                    r.get("outcome"),
                    r.get("bots"),
                    r.get("duration"),
                    json.dumps(r),
                ),
            )
        conn.commit()
        conn.close()
