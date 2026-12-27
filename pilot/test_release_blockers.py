"""Regression tests for independent acceptance findings 1, 2 and 8."""
import http.client
import json
import sqlite3
import tempfile
import traceback
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from core import Core
from semantic_provider import Provider
from telegram_adapter import Pilot, Telegram
from telegram_review import TelegramReview


def message(uid, mid, content):
    return {'update_id': uid, 'message': {
        'chat': {'id': -1001, 'type': 'supergroup'},
        'message_id': mid, 'text': content,
        'from': {'id': 42, 'is_bot': False}
    }}


class FakeTelegram:
    def __init__(self, updates):
        self.updates = list(updates)
        self.sent = []
        self.answers = 0

    def call(self, method, params):
        if method == 'getUpdates':
            return [u for u in self.updates if u['update_id'] >= params['offset']]
        if method == 'sendMessage':
            self.sent.append(params)
            return {}
        if method == 'answerCallbackQuery':
            self.answers += 1
            raise RuntimeError('Telegram rejected request')  # late callback answer
        raise AssertionError('unexpected fake API method')


class ReleaseBlockerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'pilot.sqlite'

    def test_expired_callback_answer_does_not_stall_persistent_queue(self):
        core = Core(self.path, b'm' * 32)
        api = FakeTelegram([message(1, 1, 'you are an idiot')])
        keys = {(-1001, '501'): b'k' * 32}
        review = TelegramReview(core, api, keys)
        pilot = Pilot(core, api, [-1001], review)
        pilot.poll()
        data = api.sent[0]['reply_markup']['inline_keyboard'][0][0]['callback_data']
        api.updates += [
            {'update_id': 2, 'callback_query': {
                'id': 'late-button', 'data': data, 'from': {'id': 501},
                'message': {'chat': {'id': 501}}
            }},
            message(3, 2, 'i will kill you')
        ]
        pilot.poll()
        with closing(sqlite3.connect(self.path)) as conn:
            self.assertEqual(conn.execute('SELECT offset FROM telegram_cursor').fetchone()[0], 4)
            self.assertEqual(conn.execute('SELECT count(*) FROM feedback').fetchone()[0], 1)
            self.assertIsNotNone(conn.execute('SELECT 1 FROM events WHERE message=2').fetchone())
        self.assertEqual(api.answers, 1)
        self.assertEqual(len(api.sent), 2)
        restarted = Pilot(core, api, [-1001], TelegramReview(core, api, keys))
        self.assertEqual(restarted.poll(), [])
        self.assertEqual(api.answers, 1)
        self.assertEqual(len(api.sent), 2)

    def test_invalid_token_rejected_before_any_transport(self):
        with patch('urllib.request.urlopen') as transport:
            for token in ('123456:SYNTHETIC_TOKEN ', '123456:SYNTHETIC_TOKEN\r',
                          '123456:SYNTHETIC_TOKEN\n', '123456:SYNTHETIC/TOKEN',
                          'abc:SYNTHETIC_TOKEN'):
                with self.subTest(token_shape=repr(token[-1])):
                    with self.assertRaises(ValueError) as err:
                        Telegram(token)
                    self.assertNotIn('SYNTHETIC', str(err.exception))
            transport.assert_not_called()

    def test_http_exception_is_sanitized(self):
        token = '123456:SYNTHETIC_TOKEN'
        with patch('urllib.request.urlopen', side_effect=http.client.InvalidURL('/bot' + token + '/getMe')):
            try:
                Telegram(token).call('getMe', {})
            except Exception as err:
                rendered = traceback.format_exc()
                self.assertIsInstance(err, RuntimeError)
                self.assertNotIn(token, rendered)
                self.assertEqual(str(err), 'Telegram request failed')
            else:
                self.fail('transport error was swallowed as success')

    def test_core_and_provider_share_database_and_replay_uses_no_extra_attempt(self):
        calls = []

        def transport(payload):
            calls.append(payload)
            return json.dumps({'kind': 'possible_abuse', 'confidence': 'medium',
                               'evidence': 'unhelpful!'})

        provider = Provider(self.path, 'synthetic-key', 'fixture-model', 1, transport=transport)
        core = Core(self.path, b'm' * 32, semantic_provider=provider)
        event = {'message': {'chat': {'id': -1001}, 'message_id': 1,
                             'text': 'unhelpful!'}}
        result = core.ingest(event)
        self.assertEqual(result['semantic_status'], 'evaluated')
        self.assertIn('semantic_abuse', result['signals'])
        self.assertEqual(result['moderation']['allowed_action'], 'none')
        self.assertEqual(len(calls), 1)
        self.assertEqual(core.ingest(event), result)
        with closing(sqlite3.connect(self.path)) as conn:
            self.assertEqual(conn.execute('SELECT count FROM semantic_attempts').fetchone()[0], 1)
            self.assertEqual(conn.execute('SELECT count(*) FROM audit').fetchone()[0], 1)
        self.assertEqual(len(calls), 1)


    def test_same_database_failed_provider_preserves_local_signal_and_attempt_cap(self):
        calls = []
        def transport(payload):
            calls.append(payload)
            raise OSError('synthetic provider failure')
        provider = Provider(self.path, 'synthetic-key', 'fixture-model', 1, transport=transport)
        core = Core(self.path, b'm' * 32, semantic_provider=provider)
        first = {'message': {'chat': {'id': -1001}, 'message_id': 1,
                             'text': 'i will kill you'}}
        second = {'message': {'chat': {'id': -1001}, 'message_id': 2,
                              'text': 'i will kill you'}}
        for event in (first, second, first):
            decision = core.ingest(event)
            self.assertEqual(decision['semantic_status'], 'invalid_or_failed')
            self.assertIn('explicit_threat', decision['signals'])
            self.assertEqual(decision['moderation']['priority'], 'urgent_review')
            self.assertEqual(decision['moderation']['allowed_action'], 'none')
        self.assertEqual(len(calls), 1)
        with closing(sqlite3.connect(self.path)) as conn:
            self.assertEqual(conn.execute('SELECT count FROM semantic_attempts').fetchone()[0], 1)
            self.assertEqual(conn.execute('SELECT count(*) FROM audit').fetchone()[0], 2)

    def test_stale_semantic_edit_cannot_overwrite_a_newer_decision(self):
        def event(text):
            return {'message': {'chat': {'id': -1001}, 'message_id': 1, 'text': text}}
        other = Core(self.path)
        other.ingest(event('original'))
        current = {}
        def transport(payload):
            current.update(other.ingest(event('newer edit'), edited=True))
            return json.dumps({'kind': 'possible_abuse', 'confidence': 'medium',
                               'evidence': 'stale!'})
        provider = Provider(self.path, 'synthetic-key', 'fixture-model', 1, transport=transport)
        core = Core(self.path, semantic_provider=provider)
        with self.assertRaisesRegex(ValueError, 'changed during semantic assessment'):
            core.ingest(event('stale!'), edited=True)
        self.assertEqual(other.ingest(event('newer edit')), current)
        with closing(sqlite3.connect(self.path)) as conn:
            self.assertEqual(conn.execute('SELECT count(*) FROM audit').fetchone()[0], 2)
            self.assertEqual(conn.execute('SELECT count FROM semantic_attempts').fetchone()[0], 1)


if __name__ == '__main__':
    unittest.main()
