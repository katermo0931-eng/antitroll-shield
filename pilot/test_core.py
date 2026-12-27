import unittest,tempfile,sqlite3
from pathlib import Path
from core import Core
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.path=Path(self.tmp.name)/'db'; self.core=Core(self.path)
 def msg(self,chat=1,text='hello'):
  return {'message':{'chat':{'id':chat},'message_id':1,'text':text}}
 def test_shadow(self):
  self.assertEqual(self.core.ingest(self.msg())['action'],'none')
 def test_replay(self):
  self.assertEqual(self.core.ingest(self.msg()),self.core.ingest(self.msg()))
  with sqlite3.connect(self.path) as c: self.assertEqual(c.execute('SELECT count(*) FROM audit').fetchone()[0],1)
 def test_conflict(self):
  self.core.ingest(self.msg()); self.assertRaises(ValueError,self.core.ingest,self.msg(text='changed'))
 def test_chat_scope(self):
  self.assertNotEqual(self.core.ingest(self.msg())['evidence'],self.core.ingest(self.msg(2))['evidence'])
 def test_audit(self):
  self.core.ingest(self.msg())
  with sqlite3.connect(self.path) as c: head=c.execute('SELECT hash FROM audit').fetchone()[0]
  self.assertTrue(self.core.verify(head))
  with sqlite3.connect(self.path) as c: c.execute("UPDATE audit SET payload='tampered'")
  self.assertFalse(self.core.verify(head))
 def test_no_raw_text(self):
  self.core.ingest(self.msg(text='private secret')); self.assertNotIn(b'private secret',self.path.read_bytes())
if __name__=='__main__': unittest.main()
