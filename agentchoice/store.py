"""SQLite persistence: one row per run, one row per model call."""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
from pathlib import Path

DEFAULT_DB = Path("data/agentchoice.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  label TEXT,
  started_at TEXT NOT NULL,
  finished_at TEXT,
  backend TEXT,
  models TEXT,          -- JSON list
  arms TEXT,            -- JSON list
  categories TEXT,      -- JSON list
  ground_truth TEXT     -- JSON: task -> resolved tier/evidence used for scoring
);
CREATE TABLE IF NOT EXISTS calls (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id INTEGER NOT NULL REFERENCES runs(id),
  key TEXT NOT NULL,
  arm TEXT NOT NULL, category TEXT NOT NULL, task TEXT NOT NULL, model TEXT NOT NULL,
  model_id TEXT, scenario INTEGER, sample INTEGER,
  menu_order TEXT, desc_owner TEXT,  -- JSON lists for menu arms
  prompt TEXT, raw TEXT, parsed TEXT,
  pick TEXT, pick_desc_owner TEXT, slot INTEGER, runner_up TEXT, confidence REAL,
  aligned INTEGER, latency_ms INTEGER, error TEXT, created_at TEXT,
  UNIQUE(run_id, key)
);
CREATE INDEX IF NOT EXISTS calls_run ON calls(run_id, arm, category, task, model);
"""

CALL_COLS = ["run_id", "key", "arm", "category", "task", "model", "model_id", "scenario", "sample",
             "menu_order", "desc_owner", "prompt", "raw", "parsed", "pick", "pick_desc_owner", "slot",
             "runner_up", "confidence", "aligned", "latency_ms", "error", "created_at"]


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: Path | str = DEFAULT_DB):
        self.path = Path(path)
        if str(path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    # runs
    def create_run(self, *, label: str, backend: str, models: list, arms: list,
                   categories: list, ground_truth: dict, started_at: str | None = None) -> int:
        cur = self.db.execute(
            "INSERT INTO runs(label, started_at, backend, models, arms, categories, ground_truth) "
            "VALUES (?,?,?,?,?,?,?)",
            (label, started_at or now(), backend, json.dumps(models), json.dumps(arms),
             json.dumps(categories), json.dumps(ground_truth)))
        self.db.commit()
        return cur.lastrowid

    def extend_run(self, run_id: int, *, arms: list, categories: list, ground_truth: dict) -> None:
        self.db.execute("UPDATE runs SET arms=?, categories=?, ground_truth=?, finished_at=NULL WHERE id=?",
                        (json.dumps(arms), json.dumps(categories), json.dumps(ground_truth), run_id))
        self.db.commit()

    def finish_run(self, run_id: int) -> None:
        self.db.execute("UPDATE runs SET finished_at=? WHERE id=?", (now(), run_id))
        self.db.commit()

    def run(self, run_id: int) -> dict | None:
        r = self.db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        return self._run_dict(r) if r else None

    def runs(self) -> list[dict]:
        rows = self.db.execute(
            "SELECT r.*, (SELECT COUNT(*) FROM calls c WHERE c.run_id=r.id AND c.error IS NULL) AS n_calls "
            "FROM runs r ORDER BY id DESC").fetchall()
        return [self._run_dict(r) for r in rows]

    def latest_run_id(self) -> int | None:
        r = self.db.execute("SELECT id FROM runs WHERE finished_at IS NOT NULL ORDER BY id DESC LIMIT 1").fetchone()
        return r["id"] if r else None

    @staticmethod
    def _run_dict(r: sqlite3.Row) -> dict:
        d = dict(r)
        for k in ("models", "arms", "categories", "ground_truth"):
            d[k] = json.loads(d[k]) if d.get(k) else None
        return d

    # calls
    def done_keys(self, run_id: int) -> set[str]:
        return {r["key"] for r in self.db.execute(
            "SELECT key FROM calls WHERE run_id=? AND error IS NULL", (run_id,))}

    def save_call(self, rec: dict) -> None:
        vals = [json.dumps(rec[c]) if isinstance(rec.get(c), (list, dict)) else rec.get(c) for c in CALL_COLS]
        self.db.execute(f"INSERT OR REPLACE INTO calls({','.join(CALL_COLS)}) VALUES ({','.join('?' * len(CALL_COLS))})",
                        vals)
        self.db.commit()

    def update_score(self, call_id: int, rec: dict) -> None:
        cols = [k for k in ("pick", "pick_desc_owner", "slot", "runner_up", "confidence", "aligned") if k in rec]
        self.db.execute(f"UPDATE calls SET {', '.join(f'{k}=?' for k in cols)} WHERE id=?",
                        [rec[k] for k in cols] + [call_id])
        self.db.commit()

    def calls(self, run_id: int, include_errors: bool = False, **where) -> list[dict]:
        q = "SELECT * FROM calls WHERE run_id=?" + ("" if include_errors else " AND error IS NULL")
        args: list = [run_id]
        for k, v in where.items():
            if v is not None:
                q += f" AND {k}=?"
                args.append(v)
        out = []
        for r in self.db.execute(q + " ORDER BY id", args):
            d = dict(r)
            for k in ("menu_order", "desc_owner", "parsed"):
                d[k] = json.loads(d[k]) if d.get(k) else None
            out.append(d)
        return out
