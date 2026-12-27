import tempfile, unittest
from pathlib import Path
from core import Core,digest
from pilot_review import ReviewQueue
class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.core=Core(str(Path(self.tmp.name)/'db')); self.key=b'a'*32
        self.q=ReviewQueue(self.core,{(-1,'m'):self.key})
        self.d=self.core.ingest({'message':{'chat':{'id':-1},'message_id':1,'text':'ты идиот'}})
    def test_queue(self):
        self.assertTrue(self.d['moderation']['requires_human_review']); self.assertEqual(len(self.q.pending(-1,'m',self.key)),1)
    def test_unauthorized(self):
        with self.assertRaises(PermissionError): self.q.pending(-1,'m',b'b'*32)
    def test_scope(self):
        with self.assertRaises(PermissionError): self.q.pending(-2,'m',self.key)
    def test_feedback(self):
        self.q.review(-1,'m',self.key,1,'benign',1,digest(self.d)); self.assertEqual(self.q.pending(-1,'m',self.key),[])
        self.assertEqual(self.q.feedback.regression_cases(-1)[0]['label'],'benign')
    def test_stale(self):
        with self.assertRaises(ValueError): self.q.review(-1,'m',self.key,1,'benign',1,'bad')
    def test_restart(self):
        q=ReviewQueue(self.core,{(-1,'m'):self.key}); self.assertEqual(len(q.pending(-1,'m',self.key)),1)

    def test_edited_message_returns_to_queue(self):
        self.q.review(-1,'m',self.key,1,'benign',1,digest(self.d))
        self.assertEqual(self.q.pending(-1,'m',self.key),[])
        edited=self.core.ingest({'message':{'chat':{'id':-1},'message_id':1,'text':'ты дурак!'}},edited=True)
        items=self.q.pending(-1,'m',self.key)
        self.assertEqual(len(items),1)
        self.assertEqual(items[0]['next_revision'],2)
        self.assertEqual(items[0]['decision'],edited)
        self.q.review(-1,'m',self.key,1,'violation',2,digest(edited))
        self.assertEqual(self.q.pending(-1,'m',self.key),[])
        self.assertEqual(self.q.feedback.regression_cases(-1)[0]['label'],'violation')

    def test_edit_to_benign_not_queued(self):
        self.q.review(-1,'m',self.key,1,'violation',1,digest(self.d))
        self.core.ingest({'message':{'chat':{'id':-1},'message_id':1,'text':'не согласен'}},edited=True)
        self.assertEqual(self.q.pending(-1,'m',self.key),[])
