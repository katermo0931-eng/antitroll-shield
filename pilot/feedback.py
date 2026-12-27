"""Authenticated, community-scoped feedback; no policy mutation.
Keys are provisioned by a trusted server, never exposed to Telegram users.
"""
import hashlib, hmac, json, sqlite3, time
from contextlib import closing
from core import canonical, digest
from journal import record
from state import check_format

LABELS = frozenset({'violation','benign','uncertain'})
FIELDS = frozenset({'chat','message','moderator','request','evidence','decision','label','revision','expires'})

def sign(key, body):
    return hmac.new(key, canonical(body), hashlib.sha256).hexdigest()

class Feedback:
    def __init__(self, core, keys, clock=time.time):
        self.path, self.clock = core.path, clock
        self.keys = dict(keys)
        if any(not isinstance(k,bytes) or len(k)<32 for k in self.keys.values()):
            raise ValueError('invalid signing key')
        if len(set(self.keys.values())) != len(self.keys):
            raise ValueError('keys must be unique per moderator/community')
        with closing(sqlite3.connect(self.path)) as c,c:
            c.execute('BEGIN IMMEDIATE')
            check_format(c)
            c.execute('''CREATE TABLE IF NOT EXISTS feedback(chat INTEGER,message INTEGER,revision INTEGER,moderator TEXT,request TEXT,body TEXT,receipt TEXT,PRIMARY KEY(chat,message,revision),UNIQUE(chat,moderator,request))''')

    def submit(self, body, signature):
        if not isinstance(body,dict) or set(body)!=FIELDS: raise ValueError('invalid fields')
        if any(type(body[k]) is not int for k in ('chat','message','revision','expires')): raise ValueError('invalid integers')
        if any(not isinstance(body[k],str) or not body[k] or len(body[k])>128 for k in ('moderator','request','evidence','decision','label')): raise ValueError('invalid strings')
        if body['label'] not in LABELS or body['revision']<1: raise ValueError('invalid label/revision')
        chat,mid,mod,req=(body[k] for k in ('chat','message','moderator','request'))
        key=self.keys.get((chat,mod))
        if key is None or not isinstance(signature,str) or not hmac.compare_digest(sign(key,body),signature): raise PermissionError('unauthorized feedback')
        now=self.clock()
        if not now < body['expires'] <= now+900: raise PermissionError('expired or excessive lifetime')
        encoded=canonical(body).decode()
        with closing(sqlite3.connect(self.path)) as c,c:
            c.execute('BEGIN IMMEDIATE')
            check_format(c)
            old=c.execute('SELECT body,receipt FROM feedback WHERE chat=? AND moderator=? AND request=?',(chat,mod,req)).fetchone()
            if old:
                if old[0]!=encoded: raise ValueError('conflicting replay')
                return json.loads(old[1])
            event=c.execute('SELECT evidence,decision FROM events WHERE chat=? AND message=?',(chat,mid)).fetchone()
            if not event or event[0]!=body['evidence'] or digest(json.loads(event[1]))!=body['decision']: raise ValueError('evidence/decision mismatch')
            rev=c.execute('SELECT coalesce(max(revision),0) FROM feedback WHERE chat=? AND message=?',(chat,mid)).fetchone()[0]
            if body['revision']!=rev+1: raise ValueError('stale revision')
            head=record(c, canonical({'type':'moderator_feedback','body':body}).decode())
            receipt={'revision':rev+1,'audit_head':head,'action':'none'}
            c.execute('INSERT INTO feedback VALUES(?,?,?,?,?,?,?)',(chat,mid,rev+1,mod,req,encoded,canonical(receipt).decode()))
            return receipt

    def regression_cases(self, chat):
        """Trusted internal export; latest confirmed labels only, no raw text.
        These are decision-level fixtures, not a classifier training corpus.
        """
        with closing(sqlite3.connect(self.path)) as c:
            rows=c.execute('''SELECT f.body,e.decision FROM feedback f JOIN events e ON e.chat=f.chat AND e.message=f.message WHERE f.chat=? AND f.revision=(SELECT max(g.revision) FROM feedback g WHERE g.chat=f.chat AND g.message=f.message) ORDER BY f.message''',(chat,))
            result=[]
            for body,decision in rows:
                b,d=json.loads(body),json.loads(decision)
                if b['label']=='uncertain': continue
                if b['evidence']!=d['evidence'] or b['decision']!=digest(d): continue  # superseded by an edited message
                result.append({'evidence':b['evidence'],'decision':b['decision'],'revision':b['revision'],'label':b['label'],'signals':d['signals'],'context':d['context'],'policy':d['policy']})
            return result
