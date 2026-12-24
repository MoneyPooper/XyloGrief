#!/usr/bin/env python3
"""SQLite session registry for remote attacks."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiosqlite


class SessionRegistry:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._db: Optional[aiosqlite.Connection] = None

    async def open(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._db = await aiosqlite.connect(self.db_path)
        self._db.row_factory = aiosqlite.Row
        await self._db.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                attack_id TEXT PRIMARY KEY,
                target TEXT NOT NULL,
                vectors TEXT NOT NULL,
                params TEXT,
                start_time TEXT NOT NULL,
                end_time TEXT,
                status TEXT NOT NULL,
                outcome TEXT,
                operator_id INTEGER,
                discord_message_id INTEGER
            )
            """
        )
        await self._db.commit()

    async def close(self) -> None:
        if self._db:
            await self._db.close()
            self._db = None

    async def insert(
        self,
        attack_id: str,
        target: str,
        vectors: str,
        params: str,
        operator_id: int,
        discord_message_id: int,
        status: str = "running",
    ) -> None:
        assert self._db
        now = datetime.now(timezone.utc).isoformat()
        await self._db.execute(
            """
            INSERT OR REPLACE INTO sessions
            (attack_id, target, vectors, params, start_time, status, operator_id, discord_message_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (attack_id, target, vectors, params, now, status, operator_id, discord_message_id),
        )
        await self._db.commit()

    async def mark_stopped(self, attack_id: str) -> None:
        assert self._db
        now = datetime.now(timezone.utc).isoformat()
        if attack_id == "all":
            await self._db.execute(
                "UPDATE sessions SET status='stopped', end_time=? WHERE status='running'",
                (now,),
            )
        else:
            await self._db.execute(
                "UPDATE sessions SET status='stopped', end_time=? WHERE attack_id=?",
                (now, attack_id),
            )
        await self._db.commit()

    async def list_active(self) -> List[Dict[str, Any]]:
        assert self._db
        cur = await self._db.execute(
            "SELECT * FROM sessions WHERE status='running' ORDER BY start_time DESC"
        )
        rows = await cur.fetchall()
        return [dict(r) for r in rows]

    async def query(
        self,
        target: Optional[str] = None,
        status: Optional[str] = None,
        since: Optional[str] = None,
        until: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        assert self._db
        clauses = []
        params: List[Any] = []
        if target:
            clauses.append("target LIKE ?")
            params.append(f"%{target}%")
        if status:
            clauses.append("status = ?")
            params.append(status)
        if since:
            clauses.append("start_time >= ?")
            params.append(since)
        if until:
            clauses.append("start_time <= ?")
            params.append(until)
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        cur = await self._db.execute(
            f"SELECT * FROM sessions {where} ORDER BY start_time DESC", params
        )
        rows = await cur.fetchall()
        return [dict(r) for r in rows]

    async def wipe(self) -> None:
        assert self._db
        await self._db.execute("DELETE FROM sessions")
        await self._db.commit()

    async def reconcile(self, agent: Any) -> None:
        active = await self.list_active()
        for row in active:
            st = await agent.status(row["attack_id"])
            if st is None:
                await self._db.execute(
                    "UPDATE sessions SET status='orphaned' WHERE attack_id=?",
                    (row["attack_id"],),
                )
        await self._db.commit()
