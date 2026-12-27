"""Reject incompatible local state without changing it."""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock

from core import Core

def incompatible(path):
    with closing(sqlite3.connect(path)) as c, c:
        c.execute('CREATE TABLE unrelated_state(id INTEGER PRIMARY KEY)')

def event():
    return {'message': {'chat': {'id': 42}, 'message_id': 1, 'text': 'ты идиот'}}

class DatabaseCompatibilityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / 'test.db')

    def test_existing_incompatible_db_rejected(self):
        incompatible(self.db)
        with self.assertRaisesRegex(ValueError, 'fresh database'):
            Core(self.db)

    def test_late_incompatible_db_rejected_without_writes(self):
        core = Core(self.db)
        incompatible(self.db)
        with self.assertRaisesRegex(ValueError, 'fresh database'):
            core.ingest(event())
        with closing(sqlite3.connect(self.db)) as c:
            self.assertEqual(c.execute('SELECT count(*) FROM events').fetchone()[0], 0)
            self.assertEqual(c.execute('SELECT count(*) FROM audit').fetchone()[0], 0)

    def test_late_incompatible_db_rejected_before_provider(self):
        provider = Mock()
        core = Core(self.db, semantic_provider=provider)
        incompatible(self.db)
        with self.assertRaisesRegex(ValueError, 'fresh database'):
            core.ingest(event())
        self.assertEqual(provider.mock_calls, [])

if __name__ == '__main__':
    unittest.main()
