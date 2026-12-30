"""Verify the audit CLI against a real, temporary SQLite file."""

import asyncio
import json
import sqlite3

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from gateway.cli.verify_audit import main
from gateway.core.audit import AuditService
from gateway.db.base import Base


async def _seed(url):
    engine = create_async_engine(url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSession(engine) as session:
        await AuditService().append(session, "example")
    await engine.dispose()


def test_export_anchor_and_verify(tmp_path, monkeypatch, capsys):
    path = tmp_path / "audit.db"
    url = f"sqlite+aiosqlite:///{path}"
    asyncio.run(_seed(url))
    export = tmp_path / "audit.json"
    anchors = tmp_path / "anchors.jsonl"
    monkeypatch.setenv("AUDIT_ANCHOR_PATH", str(anchors))
    args = ["verify_audit", "--db-url", url]
    monkeypatch.setattr(
        "sys.argv", [*args, "--export", str(export), "--anchor", "--verify-anchors"]
    )
    assert main() == 0
    entry = json.loads(export.read_text())[0]
    assert json.loads(anchors.read_text())["root_hash"] == entry["entry_hash"]
    with sqlite3.connect(path) as db:
        db.execute("UPDATE audit_entries SET action = ? WHERE sequence = ?", ("changed", 1))
    monkeypatch.setattr("sys.argv", args)
    assert main() == 1
    assert "first bad sequence: 1" in capsys.readouterr().out
