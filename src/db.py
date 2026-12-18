"""SQLite storage and demonstration account provisioning."""
import hashlib
import hmac
import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

ITERATIONS = 600_000
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE,
  role TEXT NOT NULL CHECK(role IN ('BORROWER','COORDINATOR')),
  salt BLOB NOT NULL CHECK(length(salt)=16), digest BLOB NOT NULL CHECK(length(digest)=32)
);
CREATE TABLE IF NOT EXISTS resources (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE,
  kind TEXT NOT NULL CHECK(kind IN ('ROOM','EQUIPMENT'))
);
CREATE TABLE IF NOT EXISTS reservations (
  id INTEGER PRIMARY KEY,
  resource_id INTEGER NOT NULL REFERENCES resources(id),
  borrower_id INTEGER NOT NULL REFERENCES users(id),
  start_utc TEXT NOT NULL, end_utc TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('PENDING','APPROVED','REJECTED','CANCELLED')),
  decision_note TEXT CHECK(decision_note IS NULL OR length(decision_note) BETWEEN 1 AND 200),
  CHECK(start_utc < end_utc)
);
CREATE INDEX IF NOT EXISTS ix_reservation_conflict ON reservations(resource_id,status,start_utc,end_utc);
CREATE INDEX IF NOT EXISTS ix_reservation_owner ON reservations(borrower_id);
"""

def hash_password(password, salt=None):
    salt = os.urandom(16) if salt is None else salt
    return salt, hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, ITERATIONS)

def verify_password(password, salt, digest):
    return hmac.compare_digest(hash_password(password, salt)[1], digest)

class Database:
    def __init__(self, path):
        self.path = Path(path)
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=5)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys=ON')
        return conn
    def initialize(self):
        with self.session() as c:
            c.executescript(SCHEMA)
            # Additive migration for databases created before CR-01.
            columns={r[1] for r in c.execute("PRAGMA table_info(reservations)")}
            if "decision_note" not in columns:
                c.execute("ALTER TABLE reservations ADD COLUMN decision_note TEXT CHECK(decision_note IS NULL OR length(decision_note) BETWEEN 1 AND 200)")
    @contextmanager
    def session(self, *, write=False):
        c = self.connect()
        try:
            if write:
                c.execute('BEGIN IMMEDIATE')
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            c.close()
    def init_demo(self):
        """Create synthetic demonstration accounts only in an empty database."""
        self.initialize()
        with self.session(write=True) as c:
            if c.execute('SELECT COUNT(*) FROM users').fetchone()[0]:
                return False
            for username,role,password in [
                ('coordinator','COORDINATOR','demo-coordinator'),
                ('student','BORROWER','demo-student'),('staff','BORROWER','demo-staff')]:
                salt,digest=hash_password(password)
                c.execute('INSERT INTO users(username,role,salt,digest) VALUES (?,?,?,?)',
                          (username,role,salt,digest))
            c.executemany('INSERT INTO resources(name,kind) VALUES (?,?)',
                          [('Room A101','ROOM'),('Laptop 01','EQUIPMENT')])
        return True
