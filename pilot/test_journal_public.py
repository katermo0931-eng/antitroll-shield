"""Public journal format and incompatible-state boundaries."""
import hashlib
import sqlite3
import struct
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock

from core import Core
from feedback import Feedback, sign

class JournalPublicTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / 'journal.sqlite')

    def test_digest_format(self):
        from journal import entry_digest
        expected = hashlib.sha256(
            b'AntiTroll/journal/v1\0' + struct.pack('>Q', 1) + bytes(32)
            + b'example'
        ).hexdigest()
        self.assertEqual(entry_digest(1, '0' * 64, 'example'), expected)
        self.assertNotEqual(entry_digest(2, '0' * 64, 'example'), expected)
        self.assertNotEqual(entry_digest(1, '1' * 64, 'example'), expected)

    def test_unversioned_database_rejected_unchanged(self):
        with closing(sqlite3.connect(self.db)) as c, c:
            c.execute('CREATE TABLE audit(seq INTEGER PRIMARY KEY, payload TEXT, hash TEXT)')
            c.execute('INSERT INTO audit VALUES(1,?,?)', ('previous', 'a' * 64))
        before = Path(self.db).read_bytes()
        with self.assertRaisesRegex(ValueError, 'fresh database'):
            Core(self.db)
        self.assertEqual(Path(self.db).read_bytes(), before)

    def test_unknown_table_refuses_provider_and_feedback(self):
        provider = Mock()
        core = Core(self.db, semantic_provider=provider)
        f = Feedback(core, {(1, 'mod'): b'k' * 32}, clock=lambda: 100)
        event = {'message': {'chat': {'id': 1}, 'message_id': 1, 'text': 'ты идиот'}}
        core.semantic_provider = None
        d = core.ingest(event)
        from core import digest
        b = dict(chat=1,message=1,moderator='mod',request='r1',evidence=d['evidence'],
                 decision=digest(d),label='benign',revision=1,expires=200)
        with closing(sqlite3.connect(self.db)) as c, c:
            c.execute('CREATE TABLE foreign_state(id INTEGER)')
        before = Path(self.db).read_bytes()
        core.semantic_provider = provider
        with self.assertRaisesRegex(ValueError, 'fresh database'):
            core.ingest({'message': {'chat': {'id': 1}, 'message_id': 2, 'text': 'ты дурак'}})
        with self.assertRaisesRegex(ValueError, 'fresh database'):
            f.submit(b, sign(b'k' * 32, b))
        self.assertEqual(provider.mock_calls, [])
        self.assertEqual(Path(self.db).read_bytes(), before)

    def test_malformed_head_fails_verification(self):
        core = Core(self.db)
        core.ingest({'message': {'chat': {'id': 1}, 'message_id': 1, 'text': 'ты идиот'}})
        with closing(sqlite3.connect(self.db)) as c, c:
            c.execute("UPDATE audit SET hash='bad'")
        self.assertFalse(core.verify('bad'))
