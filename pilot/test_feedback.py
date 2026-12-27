import tempfile, unittest, sqlite3
from pathlib import Path
from core import Core,digest
from feedback import Feedback,sign

class FeedbackTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=str(Path(self.tmp.name)/'db'); self.core=Core(self.path)
        self.key=b'a'*32; self.f=Feedback(self.core,{(1,'mod'):self.key,(2,'mod'):b'b'*32},clock=lambda:100)
        self.d=self.core.ingest({'message':{'chat':{'id':1},'message_id':7,'text':'ты идиот'}})
        self.b=dict(chat=1,message=7,moderator='mod',request='r1',evidence=self.d['evidence'],decision=digest(self.d),label='benign',revision=1,expires=200)
    def submit(self,**changes):
        b=dict(self.b,**changes); return self.f.submit(b,sign(self.key,b))
    def test_receipt(self):
        r=self.submit(); self.assertTrue(self.core.verify(r['audit_head'])); self.assertEqual(r['action'],'none')
    def test_idempotent(self): self.assertEqual(self.submit(),self.submit())
    def test_conflict(self):
        self.submit()
        with self.assertRaises(ValueError): self.submit(label='violation')
    def test_forgery(self):
        with self.assertRaises(PermissionError): self.f.submit(self.b,'0'*64)
    def test_isolation(self):
        with self.assertRaises(PermissionError): self.submit(chat=2)
    def test_expiry(self):
        with self.assertRaises(PermissionError): self.submit(expires=100)
    def test_binding(self):
        with self.assertRaises(ValueError): self.submit(decision='wrong')
    def test_correction(self):
        self.submit(); self.submit(request='r2',revision=2,label='violation'); self.assertEqual([x['label'] for x in self.f.regression_cases(1)],['violation'])
    def test_uncertain(self):
        self.submit(); self.submit(request='r2',revision=2,label='uncertain'); self.assertEqual(self.f.regression_cases(1),[])
    def test_stale(self):
        self.submit()
        with self.assertRaises(ValueError): self.submit(request='r2')
    def test_no_unreviewed(self): self.assertEqual(self.f.regression_cases(1),[])
    def test_export_isolation(self):
        self.submit(); self.assertEqual(self.f.regression_cases(2),[])
    def test_no_policy_change(self):
        self.submit(); self.assertEqual(self.core.ingest({'message':{'chat':{'id':1},'message_id':7,'text':'ты идиот'}}),self.d)
    def test_atomic(self):
        with sqlite3.connect(self.path) as c: c.execute("CREATE TRIGGER fail_audit BEFORE INSERT ON audit BEGIN SELECT RAISE(ABORT,'fail'); END")
        with self.assertRaises(sqlite3.Error): self.submit()
        self.assertEqual(self.f.regression_cases(1),[])
