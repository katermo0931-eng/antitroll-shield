"""Private moderator notifications; Telegram identity plus scoped server signing key."""
import json, secrets, sqlite3, time
from contextlib import closing
from core import digest
from pilot_review import ReviewQueue
from feedback import LABELS

class TelegramReview:
    def __init__(self, core, api, keys, clock=time.time):
        self.core,self.api,self.keys,self.clock=core,api,keys,clock
        self.queue=ReviewQueue(core,keys)
        with closing(sqlite3.connect(core.path)) as c,c:
            c.execute('CREATE TABLE IF NOT EXISTS tg_review(token TEXT PRIMARY KEY, chat INTEGER, mid INTEGER, moderator TEXT, decision TEXT, expires INTEGER, sent INTEGER DEFAULT 0, UNIQUE(chat,mid,moderator))')
    def notify(self, chat, mid, decision):
        for (scope,mod),key in self.keys.items():
            if scope!=chat: continue
            with closing(sqlite3.connect(self.core.path)) as c,c:
                c.execute('INSERT INTO tg_review(token,chat,mid,moderator,decision,expires) VALUES(?,?,?,?,?,?) ON CONFLICT(chat,mid,moderator) DO UPDATE SET token=excluded.token,decision=excluded.decision,expires=excluded.expires,sent=0 WHERE tg_review.decision!=excluded.decision',(secrets.token_urlsafe(18),chat,mid,mod,digest(decision),int(self.clock())+86400))
    def invalidate(self, chat, mid):
        with closing(sqlite3.connect(self.core.path)) as c,c:
            c.execute('DELETE FROM tg_review WHERE chat=? AND mid=?',(chat,mid))
    def flush(self, active=None):
        """Check the pilot stop/deadline before each outbound notification."""
        with closing(sqlite3.connect(self.core.path)) as c:
            rows=c.execute('SELECT t.token,t.chat,t.mid,t.moderator FROM tg_review t JOIN events e ON e.chat=t.chat AND e.message=t.mid WHERE t.sent=0 AND t.expires>? LIMIT 20',(self.clock(),)).fetchall()
        for token,chat,mid,mod in rows:
            if active is not None and not active(): return
            if (chat,mod) not in self.keys: continue
            # Persist the attempt before sending: ambiguous delivery must not be retried.
            with closing(sqlite3.connect(self.core.path)) as c,c:
                if not c.execute('UPDATE tg_review SET sent=-1 WHERE token=? AND sent=0',(token,)).rowcount: continue
            if active is not None and not active():
                # No network call was attempted; retain the pending notification.
                with closing(sqlite3.connect(self.core.path)) as c,c:
                    c.execute('UPDATE tg_review SET sent=0 WHERE token=? AND sent=-1',(token,))
                return
            self.api.call('sendMessage',{'chat_id':int(mod),'text':f'AntiTroll: review message {mid} in community {chat}. Open the original message in your community. No automatic action.', 'reply_markup':{'inline_keyboard':[[{'text':label,'callback_data':token+':'+label}] for label in sorted(LABELS)]}})
            with closing(sqlite3.connect(self.core.path)) as c,c:
                c.execute('UPDATE tg_review SET sent=1 WHERE token=?',(token,))
    def callback(self, q):
        token,sep,label=q.get('data','').partition(':')
        mod=str(q.get('from',{}).get('id'))
        if not sep or label not in LABELS or q.get('message',{}).get('chat',{}).get('id')!=q.get('from',{}).get('id'): return False
        with closing(sqlite3.connect(self.core.path)) as c:
            row=c.execute('SELECT chat,mid,moderator,decision,expires FROM tg_review WHERE token=?',(token,)).fetchone()
        if not row or row[2]!=mod or row[4]<=self.clock() or (row[0],mod) not in self.keys: return False
        with closing(sqlite3.connect(self.core.path)) as c:
            latest=c.execute('SELECT revision,body FROM feedback WHERE chat=? AND message=? ORDER BY revision DESC LIMIT 1',(row[0],row[1])).fetchone()
            rev=latest[0] if latest else 0
            if latest and json.loads(latest[1]).get('decision')==row[3]: return False
        try: self.queue.review(row[0],mod,self.keys[(row[0],mod)],row[1],label,rev+1,row[3])
        except (ValueError,PermissionError): return False
        return True
