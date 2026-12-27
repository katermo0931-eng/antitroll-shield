import tempfile, unittest
from pathlib import Path
from pilot_safety import erase
class SafetyTests(unittest.TestCase):
    def test_requires_confirmation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'pilot.sqlite'; p.write_bytes(b'data')
            with self.assertRaises(PermissionError): erase(p)
            self.assertTrue(p.exists())
    def test_erases_sidecars(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'pilot.sqlite'
            for suffix in ('','-wal','-shm','-journal'): Path(str(p)+suffix).write_bytes(b'data')
            erase(p,confirmed=True)
            self.assertEqual(list(Path(d).iterdir()),[])
    def test_deadline_survives_restart(self):
        from pilot_safety import PilotWindow
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'pilot.sqlite'
            a=PilotWindow(p,1,lambda:100)
            b=PilotWindow(p,7,lambda:86500)
            self.assertEqual(a.deadline,b.deadline)
            self.assertFalse(b.active())
    def test_stop_and_invalid_duration(self):
        from pilot_safety import PilotWindow
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'pilot.sqlite'
            with self.assertRaises(ValueError): PilotWindow(p,8)
            a=PilotWindow(p,1,lambda:100)
            self.assertTrue(a.active())
            Path(str(p)+'.stop').touch()
            self.assertFalse(a.active())
    def test_offline_expiry_cleanup(self):
        from pilot_safety import PilotWindow, cleanup_expired
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'pilot.sqlite'
            PilotWindow(p,1,lambda:100)
            self.assertFalse(cleanup_expired(p,clock=lambda:101))
            self.assertTrue(cleanup_expired(p,clock=lambda:86500))
            self.assertFalse(p.exists())
            self.assertTrue(Path(str(p)+'.stop').exists())
            self.assertFalse(cleanup_expired(p,clock=lambda:86501))

    def test_interrupted_initialisation(self):
        from core import Core
        from pilot_safety import PilotWindow, cleanup_expired
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'pilot.sqlite'
            Core(p)
            self.assertFalse(cleanup_expired(p))
            self.assertTrue(PilotWindow(p).active())
