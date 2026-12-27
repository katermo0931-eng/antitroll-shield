import unittest
from moderation import decide
class ModerationTests(unittest.TestCase):
    def d(self, signals=(), pattern='not_established', context='known_reply'):
        return decide({'signals':signals,'context':context},{'pattern':pattern})
    def test_neutral(self): self.assertEqual(self.d()['priority'],'none')
    def test_insult(self): self.assertEqual(self.d(['direct_insult'])['priority'],'review')
    def test_threat(self): self.assertEqual(self.d(['explicit_threat'])['priority'],'urgent_review')
    def test_repeated(self): self.assertIn('repeated_signals_not_confirmed',self.d(['direct_insult'],'repeated_review_signals')['reasons'])
    def test_no_escalation_without_signal(self): self.assertEqual(self.d([], 'repeated_review_signals')['priority'],'none')
    def test_context(self): self.assertIn('context_incomplete',self.d(['direct_insult'],context='insufficient_context')['reasons'])
    def test_no_sanction(self):
        for s in ([],['direct_insult'],['explicit_threat']): self.assertEqual(self.d(s)['allowed_action'],'none')
    def test_unverified(self): self.assertEqual(self.d(['explicit_threat'])['finding'],'unverified')
