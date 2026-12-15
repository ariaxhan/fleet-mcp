"""Build a seeded v1 ledger without invoking the current migration code.

The DDL is frozen from nexus/ledger.py before 5a8dbcff removed the legacy
schema (5a8dbcff^). Keep it independent of the production SCHEMA constant.
SQLite also creates its internal sqlite_sequence table for events.
"""

import sqlite3
from contextlib import closing


V1_SCHEMA = """
CREATE TABLE IF NOT EXISTS objectives (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  statement TEXT NOT NULL,
  owner TEXT,
  active INTEGER NOT NULL DEFAULT 1,
  autonomy_policy TEXT NOT NULL DEFAULT '{}',
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS plans (
  id TEXT PRIMARY KEY,
  objective_id TEXT REFERENCES objectives(id),
  name TEXT NOT NULL UNIQUE,
  kind TEXT NOT NULL,
  schedule TEXT NOT NULL DEFAULT '{}',
  inputs TEXT NOT NULL DEFAULT '{}',
  outputs TEXT NOT NULL DEFAULT '[]',
  budget TEXT NOT NULL DEFAULT '{}',
  resolution_policy TEXT NOT NULL DEFAULT '{}',
  resources TEXT NOT NULL DEFAULT '[]',
  enabled INTEGER NOT NULL DEFAULT 1,
  quarantined_at REAL,
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS observations (
  id TEXT PRIMARY KEY,
  ts REAL NOT NULL,
  source TEXT NOT NULL,
  subject TEXT,
  payload TEXT NOT NULL DEFAULT '{}',
  handled_by_task TEXT REFERENCES tasks(id)
);

CREATE TABLE IF NOT EXISTS tasks (
  id TEXT PRIMARY KEY,
  objective_id TEXT REFERENCES objectives(id),
  plan_id TEXT REFERENCES plans(id),
  origin TEXT NOT NULL,
  title TEXT NOT NULL,
  reason TEXT,
  impact TEXT,
  risk TEXT,
  cost_estimate REAL,
  state TEXT NOT NULL,
  dedupe_key TEXT,
  decided_by TEXT,
  decided_at REAL,
  created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS tasks_state ON tasks(state);
CREATE INDEX IF NOT EXISTS tasks_dedupe ON tasks(dedupe_key, state);

CREATE TABLE IF NOT EXISTS flights (
  id TEXT PRIMARY KEY,
  task_id TEXT REFERENCES tasks(id),
  plan_id TEXT NOT NULL REFERENCES plans(id),
  state TEXT NOT NULL,
  lease_until REAL,
  workspace TEXT,
  pid INTEGER,
  created_at REAL NOT NULL,
  started_at REAL,
  ended_at REAL,
  result TEXT,
  attempt INTEGER NOT NULL DEFAULT 1,
  resolution_step TEXT
);
CREATE INDEX IF NOT EXISTS flights_state ON flights(state);
CREATE INDEX IF NOT EXISTS flights_plan ON flights(plan_id, created_at);
CREATE INDEX IF NOT EXISTS flights_task ON flights(task_id);

CREATE TABLE IF NOT EXISTS artifacts (
  id TEXT PRIMARY KEY,
  flight_id TEXT NOT NULL REFERENCES flights(id),
  kind TEXT NOT NULL,
  ref TEXT NOT NULL,
  sha TEXT,
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS landings (
  id TEXT PRIMARY KEY,
  flight_id TEXT NOT NULL REFERENCES flights(id),
  target TEXT NOT NULL,
  expected_sha TEXT,
  verify_flight_id TEXT,
  state TEXT NOT NULL,
  applied_sha TEXT,
  created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS landings_state ON landings(state);

CREATE TABLE IF NOT EXISTS messages (
  id TEXT PRIMARY KEY,
  task_id TEXT REFERENCES tasks(id),
  from_flight TEXT,
  to_kind TEXT NOT NULL,
  to_ref TEXT,
  body TEXT NOT NULL,
  created_at REAL NOT NULL,
  delivered_to_flight TEXT,
  delivered_at REAL
);
CREATE INDEX IF NOT EXISTS messages_task ON messages(task_id, delivered_at);

CREATE TABLE IF NOT EXISTS gates (
  id TEXT PRIMARY KEY,
  task_id TEXT REFERENCES tasks(id),
  flight_id TEXT REFERENCES flights(id),
  question TEXT NOT NULL,
  options TEXT NOT NULL DEFAULT '[]',
  policy_reason TEXT,
  answer TEXT,
  answered_by TEXT,
  answered_at REAL,
  timeout_at REAL,
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts REAL NOT NULL,
  kind TEXT NOT NULL,
  subject TEXT,
  payload TEXT NOT NULL DEFAULT '{}',
  source TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS events_kind ON events(kind, id);
CREATE INDEX IF NOT EXISTS events_subject ON events(subject, id);

CREATE TABLE IF NOT EXISTS leases (
  resource TEXT PRIMARY KEY,
  holder_flight TEXT NOT NULL REFERENCES flights(id),
  until REAL NOT NULL
);

-- history is history: append-only, enforced here and not by callers.
CREATE TRIGGER IF NOT EXISTS events_no_update
BEFORE UPDATE ON events BEGIN
  SELECT RAISE(ABORT, 'events are append-only');
END;
CREATE TRIGGER IF NOT EXISTS events_no_delete
BEFORE DELETE ON events BEGIN
  SELECT RAISE(ABORT, 'events are append-only');
END;
CREATE TRIGGER IF NOT EXISTS flights_terminal_no_update
BEFORE UPDATE ON flights WHEN old.state IN ('landed','failed','cancelled') BEGIN
  SELECT RAISE(ABORT, 'terminal flight is history');
END;
CREATE TRIGGER IF NOT EXISTS flights_no_delete
BEFORE DELETE ON flights BEGIN
  SELECT RAISE(ABORT, 'flights are append-only');
END;
CREATE TRIGGER IF NOT EXISTS artifacts_no_update
BEFORE UPDATE ON artifacts BEGIN
  SELECT RAISE(ABORT, 'artifacts are append-only');
END;
CREATE TRIGGER IF NOT EXISTS artifacts_no_delete
BEFORE DELETE ON artifacts BEGIN
  SELECT RAISE(ABORT, 'artifacts are append-only');
END;
CREATE TRIGGER IF NOT EXISTS landings_applied_no_update
BEFORE UPDATE ON landings WHEN old.state = 'applied' BEGIN
  SELECT RAISE(ABORT, 'an applied landing is history');
END;
CREATE TRIGGER IF NOT EXISTS observations_no_delete
BEFORE DELETE ON observations BEGIN
  SELECT RAISE(ABORT, 'observations are append-only');
END;
CREATE TRIGGER IF NOT EXISTS tasks_decided_no_redecide
BEFORE UPDATE ON tasks
WHEN old.state IN ('rejected_duplicate','rejected_policy','done','abandoned') BEGIN
  SELECT RAISE(ABORT, 'a decided task is history');
END;
"""


def build(path):
    """Create a v1 ledger at path with deterministic, linked migration data.

    Objectives, observations and gates have one row each; messages has one
    delivered and one undelivered row. The seven engine tables are present,
    with one plan, task and flight and their state events.
    """
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(V1_SCHEMA)
        with conn:
            conn.execute(
                "INSERT INTO objectives (id,name,statement,owner,autonomy_policy,created_at)"
                " VALUES (?,?,?,?,?,?)",
                ("objective_v1", "v1 objective", "Preserve migration history", "operator",
                 '{"allow": ["read"], "require_gate": ["publish"]}', 1000.0),
            )
            conn.execute(
                "INSERT INTO plans (id,objective_id,name,kind,created_at) VALUES (?,?,?,?,?)",
                ("plan_v1", "objective_v1", "v1 plan", "script", 1001.0),
            )
            conn.execute(
                "INSERT INTO tasks (id,objective_id,plan_id,origin,title,state,created_at)"
                " VALUES (?,?,?,?,?,?,?)",
                ("task_v1", "objective_v1", "plan_v1", "operator", "v1 task", "running", 1002.0),
            )
            conn.execute(
                "INSERT INTO flights (id,task_id,plan_id,state,created_at,started_at)"
                " VALUES (?,?,?,?,?,?)",
                ("flight_v1", "task_v1", "plan_v1", "running", 1003.0, 1004.0),
            )
            conn.execute(
                "INSERT INTO observations (id,ts,source,subject,payload,handled_by_task)"
                " VALUES (?,?,?,?,?,?)",
                ("observation_v1", 1005.0, "probe", "task_v1",
                 '{"status": "ready"}', "task_v1"),
            )
            conn.executemany(
                "INSERT INTO messages (id,task_id,from_flight,to_kind,to_ref,body,"
                "created_at,delivered_to_flight,delivered_at) VALUES (?,?,?,?,?,?,?,?,?)",
                [
                    ("message_delivered", "task_v1", "flight_v1", "task", "task_v1",
                     "Delivered v1 message", 1006.0, "flight_v1", 1007.0),
                    ("message_pending", "task_v1", None, "task", "task_v1",
                     "Pending v1 message", 1008.0, None, None),
                ],
            )
            conn.execute(
                "INSERT INTO gates (id,task_id,flight_id,question,options,policy_reason,"
                "answer,answered_by,answered_at,timeout_at,created_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                ("gate_v1", "task_v1", "flight_v1", "Publish?", '["yes", "no"]',
                 "Publishing needs approval", "yes", "operator", 1010.0, 1100.0, 1009.0),
            )
            conn.executemany(
                "INSERT INTO events (ts,kind,subject,payload,source) VALUES (?,?,?,?,?)",
                [
                    (1002.0, "task.state", "task_v1", '{"to": "running"}', "tower"),
                    (1004.0, "flight.state", "flight_v1", '{"to": "running"}', "tower"),
                ],
            )
            conn.execute("PRAGMA user_version=1")
