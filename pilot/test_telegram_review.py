import unittest,tempfile,os
from core import Core
from telegram_review import TelegramReview
from test_telegram_adapter import update,Fake
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.core=Core(os.path.join(t.name,'db')); self.api=Fake([]); self.r=TelegramReview(self.core,self.api,{(-1,'42'):b'x'*32}); self.d=self.core.ingest(update(1)); self.r.notify(-1,1,self.d); self.r.flush(); self.data=self.api.calls[-1][1]['reply_markup']['inline_keyboard'][0][0]['callback_data']
    def q(self,mod=42): return {'from':{'id':mod},'message':{'chat':{'id':mod}},'data':self.data}
    def test_feedback(self): self.assertTrue(self.r.callback(self.q()))
    def test_wrong_user(self): self.assertFalse(self.r.callback(self.q(43)))
    def test_replay(self): self.assertTrue(self.r.callback(self.q())); self.assertFalse(self.r.callback(self.q()))
    def test_no_duplicate(self): self.r.notify(-1,1,self.d); self.r.flush(); self.assertEqual(len(self.api.calls),1)
    def test_private(self): self.assertEqual(self.api.calls[0][1]['chat_id'],42)
    def test_edit_invalidates_callback_and_pending_notification(self):
        from telegram_adapter import Pilot
        edit=update(2,text='не согласен',kind='edited_message')
        edit['edited_message']['message_id']=1
        self.api.updates=[edit]
        Pilot(self.core,self.api,[-1],self.r).poll()
        self.assertFalse(self.r.callback(self.q()))
        import sqlite3
        with sqlite3.connect(self.core.path) as c:
            self.assertEqual(c.execute('SELECT count(*) FROM tg_review').fetchone()[0],0)

    def test_ambiguous_delivery_not_retried(self):
        import sqlite3
        d=self.core.ingest(update(2)); self.r.notify(-1,2,d)
        class Ambiguous(Fake):
            def call(self,m,p):
                super().call(m,p)
                raise RuntimeError('response lost')
        a=Ambiguous([]); self.r.api=a
        with self.assertRaises(RuntimeError): self.r.flush()
        restarted=TelegramReview(self.core,a,self.r.keys)
        restarted.flush()
        self.assertEqual(len(a.calls),1)
        with sqlite3.connect(self.core.path) as c:
            self.assertEqual(c.execute('SELECT sent FROM tg_review WHERE mid=2').fetchone()[0],-1)

    def test_operator_inspection_is_read_only(self):
        import sqlite3
        from delivery_review import pending
        with sqlite3.connect(self.core.path) as c:
            c.execute('UPDATE tg_review SET sent=-1')
        rows=pending(self.core.path)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['message'],1)
        self.assertNotIn('token',rows[0])
        self.r.flush()
        self.assertEqual(len(self.api.calls),1)


    def test_stop_between_notifications(self):
        active=[True]
        class StopAfterSend(Fake):
            def call(self,m,p):
                value=super().call(m,p)
                active[0]=False
                return value
        a=StopAfterSend([]); self.r.api=a
        for mid in (2,3):
            d=self.core.ingest(update(mid)); self.r.notify(-1,mid,d)
        self.r.flush(active=lambda:active[0])
        self.assertEqual(len(a.calls),1)
        import sqlite3
        with sqlite3.connect(self.core.path) as c:
            self.assertEqual(c.execute('SELECT count(*) FROM tg_review WHERE sent=0').fetchone()[0],1)

    def test_stop_after_claim_before_send_preserves_pending(self):
        d=self.core.ingest(update(2)); self.r.notify(-1,2,d)
        flags=iter([True,False])
        count=len(self.api.calls)
        self.r.flush(active=lambda:next(flags))
        self.assertEqual(len(self.api.calls),count)
        import sqlite3
        with sqlite3.connect(self.core.path) as c:
            self.assertEqual(c.execute('SELECT sent FROM tg_review WHERE mid=2').fetchone()[0],0)

    def test_review_edited_then_reverted_message(self):
        self.assertTrue(self.r.callback(self.q()))
        edited=update(1,text='ты дурак!',kind='edited_message')
        d=self.core.ingest({'message':edited['edited_message']},edited=True)
        self.r.notify(-1,1,d); self.r.flush()
        self.data=self.api.calls[-1][1]['reply_markup']['inline_keyboard'][0][0]['callback_data']
        self.assertTrue(self.r.callback(self.q()))
        restored=self.core.ingest(update(1),edited=True)
        self.assertEqual(restored,self.d)
        self.r.notify(-1,1,restored); self.r.flush()
        self.data=self.api.calls[-1][1]['reply_markup']['inline_keyboard'][0][0]['callback_data']
        self.assertTrue(self.r.callback(self.q()))
        self.assertFalse(self.r.callback(self.q()))
