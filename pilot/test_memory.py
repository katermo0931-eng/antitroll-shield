import unittest,tempfile,sqlite3
from pathlib import Path
from core import Core
class MemoryTests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.path=Path(t.name)/'db';self.now=100000;self.core=Core(self.path,b'x'*32,lambda:self.now)
 def msg(self,i,chat=1,author=5,text='ты идиот'):
  return {'message':{'chat':{'id':chat},'message_id':i,'from':{'id':author},'text':text}}
 def test_repeat(self):
  for i in range(1,4): d=self.core.ingest(self.msg(i))
  self.assertEqual(d['memory']['pattern'],'repeated_review_signals');self.assertEqual(d['action'],'none')
 def test_chat(self):
  self.core.ingest(self.msg(1));self.assertEqual(self.core.ingest(self.msg(1,2))['memory']['prior_signals'],0)
 def test_author(self):
  self.core.ingest(self.msg(1));self.assertEqual(self.core.ingest(self.msg(2,author=6))['memory']['prior_signals'],0)
 def test_expiry(self):
  self.core.ingest(self.msg(1));self.now+=86400;self.assertEqual(self.core.ingest(self.msg(2))['memory']['prior_signals'],0)
 def test_replay(self):
  self.core.ingest(self.msg(1));self.core.ingest(self.msg(1));self.assertEqual(self.core.ingest(self.msg(2))['memory']['prior_signals'],1)
 def test_neutral(self):
  self.core.ingest(self.msg(1,text='I disagree'));self.assertEqual(self.core.ingest(self.msg(2))['memory']['prior_signals'],0)
 def test_no_key(self):
  self.assertEqual(Core(self.path).ingest(self.msg(1))['memory']['pattern'],'unavailable')
 def test_no_raw_author(self):
  self.core.ingest(self.msg(1,author=123456789));self.assertNotIn(b'123456789',self.path.read_bytes())
