import unittest
from context_engine import assess
from moderation import decide
class ContextualTests(unittest.TestCase):
 def check(self,text,expected,reply=False):
  a=assess({'text':text},reply); self.assertEqual(decide(a,{})['priority'],expected); return a
 def test_bare(self): self.assertEqual(self.check('идиот','review')['hypotheses'][0]['confidence'],'low')
 def test_reply(self): self.assertEqual(self.check('идиот','review',True)['hypotheses'][0]['confidence'],'medium')
 def test_english(self): self.check('Idiot!','review',True)
 def test_self(self): self.check('Я идиот, забыла ключи','none')
 def test_book(self): self.check('Перечитываю «Идиот» Достоевского','none')
 def test_quote(self): self.check('Он написал: «ты идиот»','none')
 def test_quote_plus_attack(self): self.check('Он написал «ты идиот», но ты дурак','review')
 def test_threat_quote(self): self.check('Он написал «я тебя убью»','urgent_review')
 def test_criticism(self): self.check('Ваше предложение экономически необоснованно','none')
 def test_english_quote(self): self.check('He said "you are an idiot"','none')
