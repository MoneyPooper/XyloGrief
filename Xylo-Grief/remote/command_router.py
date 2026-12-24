#!/usr/bin/env python3
"""Parse Discord messages into validated Xylo-Grief command dicts."""

from __future__ import annotations

import re
import shlex
from typing import Any, Dict, List

HOST_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9.\-]{0,253}[a-zA-Z0-9]$|^(\d{1,3}\.){3}\d{1,3}$")
PORT_RE = re.compile(r"^\d{1,5}$")
PORT_RANGE_RE = re.compile(r"^\d{1,5}-\d{1,5}$")

ALIASES = {
    "bf": "attack",
    "botflood": "attack",
    "pf": "attack",
    "d": "dos",
}


class CommandRouter:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.max_bots = int(config.get("max_bots_per_attack", 2000))
        self.max_duration = int(config.get("max_duration_s", 600))
        self.confirm_required = bool(config.get("confirm_own_required", True))

    def parse(self, raw: str, operator_id: int) -> Dict[str, Any]:
        try:
            parts = shlex.split(raw)
        except ValueError as e:
            raise ValueError(f"shell parse error: {e}") from e
        if not parts:
            raise ValueError("empty command")

        verb = parts[0].lower()
        verb = ALIASES.get(verb, verb)
        args = parts[1:]

        if verb == "attack":
            return self._parse_attack(args, operator_id)
        if verb == "dos":
            return self._parse_dos(args, operator_id)
        if verb == "scan":
            return self._parse_scan(args, operator_id)
        if verb == "exploits":
            return self._parse_exploits(args, operator_id)
        if verb == "status":
            return {"action": "status", "operator_id": operator_id}
        if verb == "stop":
            return self._parse_stop(args, operator_id)
        if verb == "proxies":
            if args and args[0] == "test":
                return {"action": "proxies", "operator_id": operator_id}
            raise ValueError("use !proxies test")
        if verb == "config":
            if args and args[0] == "show":
                return {"action": "config", "operator_id": operator_id}
            raise ValueError("use !config show")
        if verb == "wipe":
            return {"action": "wipe", "confirm": "confirm" in args, "operator_id": operator_id}
        raise ValueError(f"unknown verb: {verb}")

    def _parse_attack(self, args: List[str], operator_id: int) -> Dict[str, Any]:
        if len(args) < 2:
            raise ValueError("!attack <host> <port> [--vectors v1,v2] [--bots N] [--duration S]")
        host, port_s = args[0], args[1]
        self._check_host(host)
        port = self._check_port(port_s)
        opts = self._flags(args[2:])
        vectors = [v.strip() for v in opts.get("vectors", "botflood").split(",") if v.strip()]
        bots = int(opts.get("bots", 100))
        duration = int(opts.get("duration", 60))
        if bots > self.max_bots:
            raise ValueError(f"bots capped at {self.max_bots}")
        if duration > self.max_duration:
            raise ValueError(f"duration capped at {self.max_duration}s")
        if any(v.startswith("dos:") for v in vectors) and self.confirm_required:
            if "confirm-own" not in opts and opts.get("confirm_own") != "true":
                raise ValueError("DoS vectors require --confirm-own")
        return {
            "action": "attack",
            "host": host,
            "port": port,
            "vectors": vectors,
            "bots": bots,
            "duration": duration,
            "operator_id": operator_id,
            "extra": opts,
        }

    def _parse_dos(self, args: List[str], operator_id: int) -> Dict[str, Any]:
        if len(args) < 2:
            raise ValueError("!dos <target> <port> --type udp|syn|ack --rate N --duration S --confirm-own")
        target, port_s = args[0], args[1]
        self._check_host(target)
        port = self._check_port(port_s)
        opts = self._flags(args[2:])
        if self.confirm_required and "confirm-own" not in opts:
            raise ValueError("DoS requires --confirm-own")
        return {
            "action": "dos",
            "target": target,
            "port": port,
            "type": opts.get("type", "udp"),
            "rate": int(opts.get("rate", 10000)),
            "duration": int(opts.get("duration", 30)),
            "confirm_own": True,
            "operator_id": operator_id,
        }

    def _parse_scan(self, args: List[str], operator_id: int) -> Dict[str, Any]:
        if len(args) < 2:
            raise ValueError("!scan <host> <port-range>")
        host, pr = args[0], args[1]
        self._check_host(host)
        if not PORT_RANGE_RE.match(pr) and not PORT_RE.match(pr):
            raise ValueError("port-range must be N or N-M")
        return {"action": "scan", "host": host, "port_range": pr, "operator_id": operator_id}

    def _parse_exploits(self, args: List[str], operator_id: int) -> Dict[str, Any]:
        opts = self._flags(args)
        return {"action": "exploits", "version": opts.get("version", "1.20.4"), "operator_id": operator_id}

    def _parse_stop(self, args: List[str], operator_id: int) -> Dict[str, Any]:
        if not args:
            raise ValueError("!stop <attack_id|all>")
        return {"action": "stop", "attack_id": args[0], "operator_id": operator_id}

    @staticmethod
    def _flags(args: List[str]) -> Dict[str, str]:
        out: Dict[str, str] = {}
        i = 0
        while i < len(args):
            a = args[i]
            if a.startswith("--"):
                key = a[2:].replace("-", "_")
                if i + 1 < len(args) and not args[i + 1].startswith("--"):
                    out[key] = args[i + 1]
                    i += 2
                else:
                    out[key] = "true"
                    i += 1
            else:
                i += 1
        return out

    @staticmethod
    def _check_host(host: str) -> None:
        if not HOST_RE.match(host) or len(host) > 255:
            raise ValueError(f"invalid host: {host}")
        if any(c in host for c in (";", "|", "&", "`", "$", "(", ")", "<", ">", "\n", "\r")):
            raise ValueError("host contains illegal characters")

    @staticmethod
    def _check_port(port_s: str) -> int:
        if not PORT_RE.match(port_s):
            raise ValueError(f"invalid port: {port_s}")
        p = int(port_s)
        if not 1 <= p <= 65535:
            raise ValueError("port out of range")
        return p
