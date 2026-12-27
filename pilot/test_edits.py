import unittest,tempfile,os,sqlite3
from core import Core
from telegram_adapter import Pilot
from test_telegram_adapter import Fake,update
class EditTests(unittest.TestCase):
    def test_edit_reanalysis_and_audit(self):
        with tempfile.TemporaryDirectory() as d:
            core=Core(os.path.join(d,'db'))
            original=update(1)
            edit=update(2,text='не согласен',kind='edited_message')
            edit['edited_message']['message_id']=1
            p=Pilot(core,Fake([original,edit]),[-1]); p.poll()
            with sqlite3.connect(core.path) as c:
                self.assertEqual(c.execute('SELECT count(*) FROM audit').fetchone()[0],2)
                self.assertIn('false',c.execute('SELECT decision FROM events').fetchone()[0])
                head=c.execute('SELECT hash FROM audit ORDER BY seq DESC').fetchone()[0]
            self.assertTrue(core.verify(head))
            self.assertEqual(p.poll(),[])
