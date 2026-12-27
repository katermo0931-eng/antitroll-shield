"""Accept only the local state format understood by this edition."""
import sqlite3
from contextlib import closing
from pathlib import Path

FORMAT = 1
BOOTSTRAP = frozenset({'semantic_attempts', 'pilot_window'})
TABLES = BOOTSTRAP | {'events', 'signal_memory', 'audit', 'feedback',
                      'telegram_cursor', 'tg_review'}

def check_format(connection, *, initialize=False, preflight=False):
    version = connection.execute('PRAGMA user_version').fetchone()[0]
    tables = {r[0] for r in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT GLOB 'sqlite_*'")}
    valid = version == FORMAT and tables <= TABLES
    if valid:
        return
    if version == 0 and tables <= BOOTSTRAP and (initialize or preflight):
        if initialize:
            connection.execute('PRAGMA user_version = 1')
        return
    raise ValueError('Incompatible state: use a fresh database')

def check_existing(path):
    location = Path(path)
    if location.exists():
        with closing(sqlite3.connect(location.resolve().as_uri() + '?mode=ro', uri=True)) as connection:
            check_format(connection, preflight=True)
