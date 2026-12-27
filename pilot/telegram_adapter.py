"""Allowlisted, Telegram polling and private review notifications. No sanction methods."""
import http.client, json, logging, os, re, sqlite3, time, urllib.request, urllib.error
from contextlib import closing
from core import Core
from semantic_provider import from_env

class Telegram:
    def __init__(self, token):
        # Reject malformed URL path components; never echo a credential.
        if not isinstance(token, str) or not re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]+', token):
            raise ValueError('invalid bot token format')
        self.token=token
    def call(self, method, params):
        if method not in ('getUpdates','getMe','getWebhookInfo','sendMessage','answerCallbackQuery'): raise PermissionError('read only')
        try:
            req=urllib.request.Request('https://api.telegram.org/bot'+self.token+'/'+method, json.dumps(params).encode(), {'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=40) as response:
                data=json.load(response)
        except (OSError,ValueError,http.client.HTTPException):
            raise RuntimeError('Telegram request failed') from None
        if not data.get('ok'): raise RuntimeError('Telegram rejected request')
        return data['result']

def check_bot_identity(api, expected_username):
    """Fail closed unless the operator explicitly names the intended bot."""
    if not isinstance(expected_username, str):
        raise ValueError('explicit expected bot username required')
    expected = expected_username.removeprefix('@')
    if not re.fullmatch(r'[A-Za-z0-9_]{5,32}', expected):
        raise ValueError('invalid expected bot username')
    info = api.call('getMe', {})
    if not isinstance(info, dict) or info.get('is_bot') is not True:
        raise RuntimeError('invalid bot identity')
    actual = info.get('username')
    if not isinstance(actual, str) or actual.casefold() != expected.casefold():
        raise RuntimeError('unexpected bot identity')


def check_polling_ready(api):
    info=api.call('getWebhookInfo',{})
    if not isinstance(info,dict) or not isinstance(info.get('url'),str):
        raise RuntimeError('invalid webhook status')
    if info['url']:
        raise RuntimeError('active webhook; polling refused')

class Pilot:
    def __init__(self, core, api, chats, review=None, window=None):
        self.review=review
        self.window=window
        self.core,self.api,self.chats=core,api,frozenset(chats)
        if not self.chats or any(type(x) is not int or x>=0 for x in self.chats): raise ValueError('explicit group allowlist required')
        with closing(sqlite3.connect(core.path)) as c,c:
            c.execute('CREATE TABLE IF NOT EXISTS telegram_cursor(slot INTEGER PRIMARY KEY CHECK(slot=1), offset INTEGER NOT NULL)')
            c.execute('INSERT OR IGNORE INTO telegram_cursor VALUES(1,0)')
    def poll(self):
        if self.window and not self.window.active(): return []
        with closing(sqlite3.connect(self.core.path)) as c:
            offset=c.execute('SELECT offset FROM telegram_cursor').fetchone()[0]
        updates=self.api.call('getUpdates',{'offset':offset,'timeout':25,'allowed_updates':['message','channel_post','edited_message','edited_channel_post','callback_query']})
        results=[]
        for u in sorted(updates,key=lambda u:u['update_id']):
            if self.window and not self.window.active(): return results
            uid=u['update_id']
            if type(uid) is not int or uid<offset: continue
            if self.review and 'callback_query' in u:
                q=u['callback_query']; accepted=self.review.callback(q)
                # Feedback has been handled; answering a stale button is best effort.
                # A rejected acknowledgement must not poison the durable input cursor.
                try:
                    self.api.call('answerCallbackQuery',{'callback_query_id':q['id'],'text':'Recorded' if accepted else 'Unavailable or already reviewed'})
                except RuntimeError:
                    logging.getLogger(__name__).warning('Telegram callback acknowledgement failed; continuing')
            edited='edited_message' in u or 'edited_channel_post' in u
            m=u.get('message') or u.get('channel_post') or u.get('edited_message') or u.get('edited_channel_post') or {}
            chat=m.get('chat',{}).get('id')
            if chat in self.chats and isinstance(m.get('text'),str) and not m.get('from',{}).get('is_bot'):
                d=self.core.ingest({'message':m},edited=True) if edited else self.core.ingest({'message':m})
                if edited and self.review and not d['moderation']['requires_human_review']:
                    self.review.invalidate(chat,m['message_id'])
                if d['moderation']['requires_human_review']:
                    if self.review: self.review.notify(chat,m['message_id'],d)
                    results.append({'chat':chat,'message':m['message_id'],'decision':d})
            with closing(sqlite3.connect(self.core.path)) as c,c:
                c.execute('UPDATE telegram_cursor SET offset=max(offset,?) WHERE slot=1',(uid+1,))
            offset=uid+1
        if self.review and (not self.window or self.window.active()):
            self.review.flush(active=self.window.active if self.window else None)
        return results

def main():
    os.umask(0o077)
    path=os.environ.get('ANTITROLL_DB','pilot.sqlite')
    from pathlib import Path
    from state import check_existing
    check_existing(path)
    from pilot_safety import cleanup_expired
    if cleanup_expired(path): return
    if Path(str(path)+'.stop').exists(): return
    api=Telegram(os.environ['TELEGRAM_BOT_TOKEN'])
    check_bot_identity(api, os.environ.get('ANTITROLL_EXPECTED_BOT_USERNAME'))
    check_polling_ready(api)
    core=Core(path,bytes.fromhex(os.environ['ANTITROLL_MEMORY_KEY']))
    core.semantic_provider=from_env(path)
    chats=[int(x) for x in os.environ['ANTITROLL_CHAT_IDS'].split(',')]
    from telegram_review import TelegramReview
    keys={(int(x['chat']),str(int(x['moderator']))):bytes.fromhex(x['key']) for x in json.loads(os.environ.get('ANTITROLL_REVIEW_KEYS','[]'))}
    if any(chat not in chats or int(mod)<=0 for chat,mod in keys): raise ValueError('invalid moderator scope')
    from pilot_safety import PilotWindow
    window=PilotWindow(path,int(os.environ.get('ANTITROLL_PILOT_DAYS','7')))
    pilot=Pilot(core,api,chats,TelegramReview(core,api,keys) if keys else None,window)
    while window.active():
        try:
            pilot.poll()
        except RuntimeError: time.sleep(10)
    if window.expired():
        # Persist a stop marker before erasure to prevent accidental restart.
        from pathlib import Path
        from pilot_safety import erase
        Path(str(path)+".stop").touch()
        erase(path,confirmed=True)

if __name__=='__main__': main()
