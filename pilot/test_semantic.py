import unittest
from semantic import enrich
from context_engine import assess
class SemanticTests(unittest.TestCase):
    def run_case(self,text,output,reply=True):
        m={'text':text}
        if reply: m['reply_to_message']={'text':'proposal'}
        return enrich(m,assess(m),lambda _:output)
    def test_indirect(self):
        r=self.run_case('Как всегда, гений!',{'kind':'possible_abuse','evidence':'гений','confidence':'medium'})
        self.assertIn('semantic_abuse',r['signals'])
    def test_fabricated(self):
        self.assertEqual(self.run_case('hello',{'kind':'possible_abuse','evidence':'invented','confidence':'high'})['semantic_status'],'invalid_or_failed')
    def test_no_downgrade(self):
        self.assertIn('explicit_threat',self.run_case('я тебя убью',{'kind':'no_signal','evidence':'','confidence':'high'})['signals'])
    def test_no_provider(self):
        m={'text':'идиот'}; self.assertEqual(enrich(m,assess(m))['semantic_status'],'unavailable')
    def test_fast(self):
        self.assertNotIn('semantic_status',self.run_case('hello',None,False))
    def test_no_raw(self):
        self.assertNotIn('гений',str(self.run_case('гений!',{'kind':'possible_abuse','evidence':'гений','confidence':'medium'})))
