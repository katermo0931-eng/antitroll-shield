"""Offline, read-only inspection of ambiguous moderator notifications."""
import argparse
import json
import sqlite3
from pathlib import Path
from contextlib import closing

def pending(path):
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro', uri=True)) as c:
        return [dict(zip(('chat','message','moderator','expires'), row)) for row in c.execute('SELECT chat,mid,moderator,expires FROM tg_review WHERE sent=-1 ORDER BY chat,mid,moderator')]

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('database')
    print(json.dumps(pending(p.parse_args().database)))
