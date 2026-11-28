"""SQLite queue and transactionally checkpointed project history."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import uuid4


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path):
        self.path = path
        with self.db() as db:
            db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, title TEXT NOT NULL, created TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS jobs(
              id TEXT PRIMARY KEY, project TEXT NOT NULL, base TEXT, brief TEXT NOT NULL,
              status TEXT NOT NULL, stage TEXT NOT NULL, checkpoint TEXT NOT NULL,
              created TEXT NOT NULL, updated TEXT NOT NULL, control TEXT, error TEXT);
            CREATE TABLE IF NOT EXISTS events(
              id INTEGER PRIMARY KEY, job TEXT NOT NULL, kind TEXT NOT NULL,
              stage TEXT NOT NULL, payload TEXT NOT NULL, at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS versions(
              id TEXT PRIMARY KEY, project TEXT NOT NULL, parent TEXT, commit_sha TEXT NOT NULL,
              html TEXT NOT NULL, job TEXT NOT NULL, created TEXT NOT NULL);
            """)

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def recover(self):
        with self.db() as db:
            db.execute("""UPDATE jobs SET status=CASE control WHEN 'pause' THEN 'paused'
                       WHEN 'cancel' THEN 'cancelled' ELSE 'queued' END, control=NULL
                       WHERE status='running'""")

    def enqueue(self, title, brief, project=None, base=None):
        if not isinstance(brief, str) or not 8 <= len(brief.strip()) <= 2400:
            raise ValueError("需求須為 8 至 2400 字")
        now, job = timestamp(), uuid4().hex
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT count(*) FROM jobs WHERE status IN ('queued','running')").fetchone()[0] >= 4:
                raise ValueError("工作佇列已滿")
            if project:
                if not db.execute("SELECT 1 FROM versions WHERE id=? AND project=?", (base, project)).fetchone():
                    raise ValueError("找不到該專案版本")
            else:
                if not isinstance(title, str) or not 2 <= len(title.strip()) <= 100:
                    raise ValueError("專案名稱須為 2 至 100 字")
                project = uuid4().hex
                db.execute("INSERT INTO projects VALUES(?,?,?)", (project, title.strip(), now))
            db.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       (job, project, base, brief.strip(), "queued", "queued", "{}", now, now, None, None))
            self.insert_event(db, job, "system", "queued", {"message":"需求已入列"})
        return job

    def claim(self):
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM jobs WHERE status='queued' ORDER BY created,rowid LIMIT 1").fetchone()
            if not row:
                return None
            db.execute("UPDATE jobs SET status='running',updated=? WHERE id=?", (timestamp(), row["id"]))
            return dict(row)

    def job(self, job):
        with self.db() as db:
            row = db.execute("SELECT * FROM jobs WHERE id=?", (job,)).fetchone()
            if not row:
                return None
            result = dict(row)
            result.pop("checkpoint")
            result["events"] = [{**dict(e), "payload": json.loads(e["payload"])} for e in db.execute(
                "SELECT * FROM events WHERE job=? ORDER BY id", (job,))]
            result["version"] = self.as_dict(db.execute("SELECT id,commit_sha FROM versions WHERE job=?", (job,)).fetchone())
            return result

    @staticmethod
    def as_dict(row):
        return dict(row) if row else None

    def version(self, version):
        with self.db() as db:
            return self.as_dict(db.execute("SELECT * FROM versions WHERE id=?", (version,)).fetchone())

    def project(self, project):
        with self.db() as db:
            return self.as_dict(db.execute("SELECT * FROM projects WHERE id=?", (project,)).fetchone())

    def listing(self):
        with self.db() as db:
            return {"projects": [dict(r) for r in db.execute("SELECT * FROM projects ORDER BY created DESC")],
                    "jobs": [dict(r) for r in db.execute(
                        "SELECT id,project,base,brief,status,stage,created,updated FROM jobs ORDER BY created DESC,rowid DESC")],
                    "versions": [dict(r) for r in db.execute(
                        "SELECT id,project,parent,commit_sha,job,created FROM versions ORDER BY created DESC,rowid DESC")]}

    @staticmethod
    def insert_event(db, job, kind, stage, payload):
        db.execute("INSERT INTO events(job,kind,stage,payload,at) VALUES(?,?,?,?,?)",
                   (job, kind, stage, json.dumps(payload, ensure_ascii=False), timestamp()))

    def stage(self, job, stage, message):
        with self.db() as db:
            db.execute("UPDATE jobs SET stage=?,updated=? WHERE id=?", (stage, timestamp(), job))
            self.insert_event(db, job, "system", stage, {"message":message})

    def checkpoint(self, job, state, kind, stage, result):
        with self.db() as db:
            db.execute("UPDATE jobs SET checkpoint=?,updated=? WHERE id=?",
                       (json.dumps(state, ensure_ascii=False), timestamp(), job))
            self.insert_event(db, job, kind, stage, result)

    def control(self, job, action):
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT status,control FROM jobs WHERE id=?", (job,)).fetchone()
            if not row:
                raise ValueError("找不到任務")
            status = row["status"]
            if action == "resume" and status in {"paused","failed"}:
                db.execute("UPDATE jobs SET status='queued',control=NULL,error=NULL,updated=? WHERE id=?", (timestamp(), job))
            elif action in {"pause","cancel"} and status == "running":
                if row["control"] == "cancel":
                    raise ValueError("取消已在處理中")
                db.execute("UPDATE jobs SET control=?,updated=? WHERE id=?", (action, timestamp(), job))
            elif action in {"pause","cancel"} and status in ({"queued","paused","failed"} if action == "cancel" else {"queued"}):
                db.execute("UPDATE jobs SET status=?,updated=? WHERE id=?",
                           ("paused" if action == "pause" else "cancelled", timestamp(), job))
            else:
                raise ValueError("此狀態無法執行該操作")
            self.insert_event(db, job, "system", action, {"message":f"收到操作 {action}"})

    def finish(self, job, status, error=None, version=None):
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            control = db.execute("SELECT control FROM jobs WHERE id=?", (job,)).fetchone()[0]
            if control:
                status, version, error = ("paused" if control == "pause" else "cancelled"), None, None
            if version:
                db.execute("INSERT INTO versions VALUES(?,?,?,?,?,?,?)", version)
            db.execute("UPDATE jobs SET status=?,control=NULL,error=?,updated=? WHERE id=?",
                       (status, error, timestamp(), job))
            self.insert_event(db, job, "system", status, {"message":error or status})
