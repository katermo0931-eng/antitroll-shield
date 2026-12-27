"""Local moderator console. OS access is required; per-chat credentials are separate."""
import argparse, json, os, sqlite3, time, uuid
from contextlib import closing
from core import Core, digest
from feedback import Feedback, sign

class ReviewQueue:
    def __init__(self, core, keys):
        self.core=core
        self.feedback=Feedback(core, keys)
    def pending(self, chat, moderator, key):
        import hmac
        expected=self.feedback.keys.get((chat,moderator))
        if expected is None or not hmac.compare_digest(expected,key):
            raise PermissionError('unauthorized moderator')
        with closing(sqlite3.connect(self.core.path)) as c:
            rows=c.execute('''SELECT e.message,e.evidence,e.decision,f.revision,f.body FROM events e
                LEFT JOIN feedback f ON f.chat=e.chat AND f.message=e.message AND f.revision=(
                    SELECT max(revision) FROM feedback WHERE chat=e.chat AND message=e.message)
                WHERE e.chat=? ORDER BY e.message''',(chat,))
            result=[]
            for mid,evidence,raw,revision,body in rows:
                d=json.loads(raw)
                if not d['moderation']['requires_human_review']: continue
                latest=json.loads(body) if body is not None else {}
                if latest.get('evidence')==evidence and latest.get('decision')==digest(d): continue
                result.append({'message':mid,'decision':d,'next_revision':(revision or 0)+1})
            return result
    def review(self, chat, moderator, key, message, label, revision, expected_digest):
        with closing(sqlite3.connect(self.core.path)) as c:
            row=c.execute('SELECT evidence,decision FROM events WHERE chat=? AND message=?',(chat,message)).fetchone()
        if not row or digest(json.loads(row[1]))!=expected_digest:
            raise ValueError('missing or changed decision')
        body=dict(chat=chat,message=message,moderator=moderator,request=uuid.uuid4().hex,evidence=row[0],decision=expected_digest,label=label,revision=revision,expires=int(time.time())+120)
        return self.feedback.submit(body,sign(key,body))

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(); p.add_argument('action',choices=['pending','review']); p.add_argument('--chat',type=int,required=True); p.add_argument('--moderator',required=True); p.add_argument('--message',type=int); p.add_argument('--label'); p.add_argument('--revision',type=int,default=1); p.add_argument('--digest'); a=p.parse_args()
    keys={(int(x['chat']),x['moderator']):bytes.fromhex(x['key']) for x in json.loads(os.environ['ANTITROLL_REVIEW_KEYS'])}
    key=bytes.fromhex(os.environ['ANTITROLL_REVIEW_KEY'])
    q=ReviewQueue(Core(os.environ.get('ANTITROLL_DB','pilot.sqlite')),keys)
    result=q.pending(a.chat,a.moderator,key) if a.action=='pending' else q.review(a.chat,a.moderator,key,a.message,a.label,a.revision,a.digest)
    if a.action=='pending':
        for item in result: item['digest']=digest(item['decision'])
    print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__': main()
