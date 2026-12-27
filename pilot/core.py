"""Shadow-only moderation core; no Telegram write operations."""
import hashlib, json, sqlite3, time
from memory import observe
from moderation import decide
from context_engine import assess
from semantic import enrich
from contextlib import closing
from state import check_format
from journal import record, verify_history

def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()

def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()

class Core:
    def __init__(self,path, memory_key=None, clock=time.time, semantic_provider=None):
        self.path=path; self.semantic_provider=semantic_provider
        if memory_key is not None and (not isinstance(memory_key,bytes) or len(memory_key)<32): raise ValueError("memory key must be at least 32 bytes")
        self.memory_key=memory_key; self.clock=clock
        with closing(sqlite3.connect(path)) as c, c:
            c.execute('BEGIN IMMEDIATE')
            check_format(c, initialize=True)
            c.execute('CREATE TABLE IF NOT EXISTS events(chat INTEGER, message INTEGER, evidence TEXT, decision TEXT, PRIMARY KEY(chat,message))')
            c.execute('CREATE TABLE IF NOT EXISTS signal_memory(chat INTEGER, actor TEXT, message INTEGER, seen INTEGER, PRIMARY KEY(chat,message))')
            c.execute('CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY, payload TEXT, hash TEXT)')
    def ingest(self, update, *, edited=False):
        m=update['message']; chat=m['chat']['id']; mid=m['message_id']
        if type(chat) is not int or type(mid) is not int: raise ValueError('invalid identifiers')
        # Do not persist author identity or message text in this prototype.
        evidence=digest({'chat':chat,'message':mid,'text':m.get('text',''),'reply':m.get('reply_to_message',{}).get('message_id')})
        reply=m.get('reply_to_message',{}).get('message_id')
        # The optional Provider reserves its persistent attempt in the same DB.
        # Never invoke it while holding the Core write transaction. The worker is
        # single-ingester; the snapshots below also reject a concurrent stale edit.
        external_assessment=None
        if self.semantic_provider is not None:
            with closing(sqlite3.connect(self.path)) as c:
                check_format(c)
                prior=c.execute('SELECT evidence,decision FROM events WHERE chat=? AND message=?',(chat,mid)).fetchone()
                if prior:
                    if prior[0]==evidence: return json.loads(prior[1])
                    if not edited: raise ValueError('conflicting replay')
                context_known=type(reply) is int and c.execute('SELECT 1 FROM events WHERE chat=? AND message=?',(chat,reply)).fetchone() is not None
            external_assessment=enrich(m,assess(m,context_known),self.semantic_provider)
        with closing(sqlite3.connect(self.path)) as c, c:
            c.execute('BEGIN IMMEDIATE')
            check_format(c)
            old=c.execute('SELECT evidence,decision FROM events WHERE chat=? AND message=?',(chat,mid)).fetchone()
            if old:
                if old[0]==evidence: return json.loads(old[1])
                if not edited: raise ValueError('conflicting replay')
            known=type(reply) is int and c.execute('SELECT 1 FROM events WHERE chat=? AND message=?',(chat,reply)).fetchone() is not None
            if external_assessment is not None:
                if old!=prior or known!=context_known:
                    raise ValueError('event or reply context changed during semantic assessment')
                assessment=external_assessment
            else:
                assessment=enrich(m,assess(m,known))
            if old:
                c.execute('DELETE FROM signal_memory WHERE chat=? AND message=?',(chat,mid))
            decision={'mode':'shadow','action':'none','evidence':evidence,'policy':'0.4',**assessment}
            decision['memory']=observe(c,chat,m,decision['signals'],self.memory_key,int(self.clock()))
            decision['moderation']=decide(decision,decision['memory'])
            c.execute('INSERT OR REPLACE INTO events VALUES(?,?,?,?)',(chat,mid,evidence,canonical(decision).decode()))
            record(c, canonical({'chat':chat,'message':mid,'decision':decision}).decode())
            return decision
    def verify(self,expected_head):
        with closing(sqlite3.connect(self.path)) as c:
            try:
                check_format(c)
            except ValueError:
                return False
            return verify_history(c, expected_head)
