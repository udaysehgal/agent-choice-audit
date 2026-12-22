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


# The llms_txt arm pastes the whole of openbenchmarks.com/llms.txt (about 55 KB) into
# its prompt. The run already keeps that text in ground_truth["_llms_txt"], so each
# stored prompt holds this marker instead and calls() puts the text back on read.
LLMS_MARK = "<<llms.txt: runs.ground_truth._llms_txt.text>>"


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

    def set_ground_truth(self, run_id: int, ground_truth: dict) -> None:
        self.db.execute("UPDATE runs SET ground_truth=? WHERE id=?", (json.dumps(ground_truth), run_id))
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

    def save_call(self, rec: dict, llms_text: str | None = None) -> None:
        if llms_text and rec.get("prompt") and llms_text in rec["prompt"]:
            rec = {**rec, "prompt": rec["prompt"].replace(llms_text, LLMS_MARK)}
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
        llms_text = None
        for r in self.db.execute(q + " ORDER BY id", args):
            d = dict(r)
            if d.get("prompt") and LLMS_MARK in d["prompt"]:
                if llms_text is None:
                    gt = (self.run(run_id) or {}).get("ground_truth") or {}
                    llms_text = (gt.get("_llms_txt") or {}).get("text") or ""
                d["prompt"] = d["prompt"].replace(LLMS_MARK, llms_text)
            for k in ("menu_order", "desc_owner", "parsed"):
                d[k] = json.loads(d[k]) if d.get(k) else None
            out.append(d)
        return out

    # maintenance
    def delete_run(self, run_id: int) -> None:
        self.db.execute("DELETE FROM calls WHERE run_id=?", (run_id,))
        self.db.execute("DELETE FROM runs WHERE id=?", (run_id,))
        self.db.commit()

    def prune(self) -> dict:
        """Delete runs where no call succeeded, store llms.txt prompts by reference,
        and reclaim the space. Successful calls and their answers are untouched."""
        empty = [r["id"] for r in self.db.execute(
            "SELECT r.id FROM runs r WHERE NOT EXISTS "
            "(SELECT 1 FROM calls c WHERE c.run_id=r.id AND c.error IS NULL)")]
        for rid in empty:
            self.delete_run(rid)
        compacted = 0
        for r in self.runs():
            text = ((r.get("ground_truth") or {}).get("_llms_txt") or {}).get("text")
            if not text:
                continue
            for c in self.db.execute("SELECT id, prompt FROM calls WHERE run_id=? AND arm='llms_txt'",
                                     (r["id"],)).fetchall():
                if c["prompt"] and text in c["prompt"]:
                    self.db.execute("UPDATE calls SET prompt=? WHERE id=?",
                                    (c["prompt"].replace(text, LLMS_MARK), c["id"]))
                    compacted += 1
        self.db.commit()
        self.db.execute("VACUUM")
        return {"deleted_runs": empty, "compacted_prompts": compacted}
