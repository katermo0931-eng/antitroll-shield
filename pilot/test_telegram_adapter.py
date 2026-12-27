import unittest,tempfile,os
from core import Core
from telegram_adapter import Pilot,Telegram
class Fake:
    def __init__(self,updates): self.updates=updates; self.calls=[]
    def call(self,m,p): self.calls.append((m,p)); return self.updates

def update(i,chat=-1,text='ты идиот',kind='message',bot=False):
    return {'update_id':i,kind:{'chat':{'id':chat},'message_id':i,'text':text,'from':{'id':1,'is_bot':bot}}}
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.core=Core(os.path.join(self.tmp.name,'db'))
    def test_allowlist(self):
        a=Fake([update(1,-2),update(2)]); p=Pilot(self.core,a,[-1]); self.assertEqual([x['message'] for x in p.poll()],[2]); self.assertEqual(p.poll(),[]); self.assertEqual(a.calls[-1][1]['offset'],3)
    def test_channel(self): self.assertEqual(len(Pilot(self.core,Fake([update(1,kind='channel_post')]),[-1]).poll()),1)
    def test_benign(self): self.assertEqual(Pilot(self.core,Fake([update(1,text='не согласен')]),[-1]).poll(),[])
    def test_bot(self): self.assertEqual(Pilot(self.core,Fake([update(1,bot=True)]),[-1]).poll(),[])
    def test_restart(self):
        a=Fake([update(1)]); Pilot(self.core,a,[-1]).poll(); self.assertEqual(Pilot(self.core,a,[-1]).poll(),[])
    def test_no_writes(self):
        with self.assertRaises(PermissionError): Telegram('1:test').call('deleteMessage',{})
    def test_empty_allowlist(self):
        with self.assertRaises(ValueError): Pilot(self.core,Fake([]),[])

    def test_crash_after_ingest_replay(self):
        import sqlite3
        class Review:
            def notify(self,*args): raise RuntimeError('interrupted')
        a=Fake([update(1)])
        with self.assertRaises(RuntimeError): Pilot(self.core,a,[-1],Review()).poll()
        self.assertEqual(len(Pilot(self.core,a,[-1]).poll()),1)
        with sqlite3.connect(self.core.path) as c:
            self.assertEqual(c.execute('SELECT count(*) FROM audit').fetchone()[0],1)
            self.assertEqual(c.execute('SELECT offset FROM telegram_cursor').fetchone()[0],2)

    def test_polling_preflight(self):
        from telegram_adapter import check_polling_ready
        a=Fake({'url':''}); check_polling_ready(a)
        self.assertEqual(a.calls,[('getWebhookInfo',{})])
        for status in ({'url':'https://example.org/hook'}, {}, None):
            with self.assertRaises(RuntimeError): check_polling_ready(Fake(status))

    def test_self_hosted_bot_identity(self):
        from telegram_adapter import check_bot_identity
        a = Fake({'is_bot': True, 'username': 'ExampleGuardBot'})
        check_bot_identity(a, '@exampleguardbot')
        self.assertEqual(a.calls, [('getMe', {})])

    def test_wrong_bot_identity(self):
        from telegram_adapter import check_bot_identity
        with self.assertRaises(RuntimeError):
            check_bot_identity(Fake({'is_bot': True, 'username': 'OtherGuardBot'}), 'ExampleGuardBot')

    def test_missing_or_invalid_expected_identity(self):
        from telegram_adapter import check_bot_identity
        for expected in (None, '', '@', 'wrong name', 'a'*33):
            a = Fake({'is_bot': True, 'username': 'ExampleGuardBot'})
            with self.assertRaises(ValueError):
                check_bot_identity(a, expected)
            self.assertEqual(a.calls, [])

    def test_nonbot_or_bad_response(self):
        from telegram_adapter import check_bot_identity
        for info in (None, {}, {'is_bot': False, 'username': 'ExampleGuardBot'},
                     {'is_bot': True, 'username': 123}):
            with self.assertRaises(RuntimeError):
                check_bot_identity(Fake(info), 'ExampleGuardBot')
