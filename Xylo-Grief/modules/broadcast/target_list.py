#!/usr/bin/env python3
"""Target loader + validation for multi-target broadcast."""

from __future__ import annotations

import csv
import ipaddress
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

log = logging.getLogger("xylo.broadcast.targets")


class TargetList:
    def __init__(self):
        self.targets: List[Dict[str, Any]] = []

    def load_file(self, path: Path) -> None:
        text = path.read_text().strip()
        if path.suffix == ".json":
            data = json.loads(text)
            if isinstance(data, list):
                for item in data:
                    self._add(item.get("host"), item.get("port", 25565), item)
            elif isinstance(data, dict) and "targets" in data:
                for item in data["targets"]:
                    self._add(item.get("host"), item.get("port", 25565), item)
        elif path.suffix == ".csv":
            with path.open() as f:
                reader = csv.DictReader(f)
                for row in reader:
                    self._add(row.get("host"), int(row.get("port", 25565)), row)
        else:
            for line in text.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if ":" in line:
                    host, port_s = line.rsplit(":", 1)
                    self._add(host.strip(), int(port_s.strip()), {})
                else:
                    self._add(line, 25565, {})

    def load_scan(self, scan_json: Path) -> None:
        data = json.loads(scan_json.read_text())
        for item in data.get("hosts", data if isinstance(data, list) else []):
            self._add(item.get("host") or item.get("ip"), item.get("port", 25565), item)

    def load_cidr(self, cidr: str, port_range: str = "25565") -> None:
        net = ipaddress.ip_network(cidr, strict=False)
        if net.num_addresses > 1024:
            log.warning("CIDR %s has %d hosts — scale cap warning", cidr, net.num_addresses)
        ports = self._expand_ports(port_range)
        for ip in net.hosts():
            for p in ports:
                self._add(str(ip), p, {"from_cidr": cidr})

    def _expand_ports(self, port_range: str) -> List[int]:
        if "-" in port_range:
            a, b = port_range.split("-", 1)
            return list(range(int(a), int(b) + 1))
        return [int(port_range)]

    def _add(self, host: Optional[str], port: int, meta: Dict[str, Any]) -> None:
        if not host:
            return
        entry = {
            "host": host,
            "port": int(port),
            "vectors": meta.get("vectors"),
            "weight": float(meta.get("weight", 1.0)),
            "rate_cap": meta.get("rate_cap"),
            "skip": bool(meta.get("skip", False)),
        }
        self.targets.append(entry)

    def dedup(self) -> None:
        seen = set()
        out = []
        for t in self.targets:
            key = (t["host"], t["port"])
            if key in seen:
                continue
            seen.add(key)
            out.append(t)
        self.targets = out

    def sort_by_weight(self, reverse: bool = True) -> None:
        self.targets.sort(key=lambda t: t.get("weight", 1.0), reverse=reverse)

    def filter_skips(self) -> None:
        self.targets = [t for t in self.targets if not t.get("skip")]

    def as_list(self) -> List[Dict[str, Any]]:
        return list(self.targets)
