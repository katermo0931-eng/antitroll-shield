import unittest,tempfile
from pathlib import Path
from core import Core
class ContextTests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.core=Core(Path(t.name)/'db')
 def send(self,text,mid=1,chat=1,reply=None):
  m={'chat':{'id':chat},'message_id':mid,'text':text}
  if reply is not None: m['reply_to_message']={'message_id':reply}
  return self.core.ingest({'message':m})
 def test_criticism(self): self.assertEqual(self.send('I disagree with your argument')['assessment'],'no_signal')
 def test_insult(self): self.assertEqual(self.send('Ты идиот')['recommendation'],'human_review')
 def test_threat(self): self.assertIn('explicit_threat',self.send('I will kill you')['signals'])
 def test_quote_no_sanction(self): self.assertEqual(self.send('He said "you are an idiot"')['action'],'none')
 def test_known_reply(self):
  self.send('hello'); self.assertEqual(self.send('reply',2,reply=1)['context'],'known_reply')
 def test_cross_chat(self):
  self.send('hello'); self.assertEqual(self.send('reply',2,chat=2,reply=1)['context'],'insufficient_context')
 def test_missing(self): self.assertEqual(self.send(None)['assessment'],'unassessed')
