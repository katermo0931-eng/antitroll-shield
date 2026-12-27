"""Offline pilot shutdown and data erasure. Stop all workers before erasure."""
import argparse
from pathlib import Path

def erase(path, *, confirmed=False):
    if not confirmed: raise PermissionError('explicit offline erasure confirmation required')
    p=Path(path)
    if not p.is_file() or p.is_symlink(): raise ValueError('expected regular pilot database')
    for suffix in ('-wal','-shm','-journal',''):
        f=Path(str(p)+suffix)
        if f.exists(): f.unlink()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('database'); p.add_argument('--confirm-stopped-and-erase',action='store_true')
    p.add_argument('--cleanup-expired-offline',action='store_true')
    a=p.parse_args()
    if a.cleanup_expired_offline:
        if not a.confirm_stopped_and_erase: raise PermissionError('confirm stopped workers')
        cleanup_expired(a.database)
    else: erase(a.database,confirmed=a.confirm_stopped_and_erase)

class PilotWindow:
    """Persistent deadline; restarting cannot extend an existing pilot."""
    def __init__(self, path, days=7, clock=None):
        import sqlite3, time
        from contextlib import closing
        if type(days) is not int or not 1 <= days <= 7: raise ValueError('pilot days must be 1..7')
        self.clock=clock or time.time
        self.path=path
        now=self.clock()
        with closing(sqlite3.connect(path)) as c,c:
            c.execute('CREATE TABLE IF NOT EXISTS pilot_window(slot INTEGER PRIMARY KEY CHECK(slot=1), deadline REAL NOT NULL)')
            c.execute('INSERT OR IGNORE INTO pilot_window VALUES(1,?)',(now+days*86400,))
            self.deadline=c.execute('SELECT deadline FROM pilot_window WHERE slot=1').fetchone()[0]
    def expired(self):
        return self.clock() >= self.deadline
    def active(self):
        return self.clock()<self.deadline and not Path(str(self.path)+'.stop').exists()

def cleanup_expired(path, *, clock=None):
    """Offline maintenance: caller must ensure the bot is stopped."""
    import sqlite3, time
    from contextlib import closing
    p=Path(path)
    if not p.exists(): return False
    if p.is_symlink() or not p.is_file(): raise ValueError('invalid database')
    with closing(sqlite3.connect(p.absolute().as_uri()+'?mode=ro',uri=True)) as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pilot_window'").fetchone():
            return False  # Interrupted initialisation; no pilot deadline exists yet.
        row=c.execute('SELECT deadline FROM pilot_window WHERE slot=1').fetchone()
    if not row or (clock or time.time)()<row[0]: return False
    Path(str(p)+'.stop').touch(mode=0o600)
    erase(p,confirmed=True)
    return True

if __name__=='__main__': main()
