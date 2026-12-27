"""Bounded, community-scoped signal history; never an automatic sanction."""
import hmac, hashlib
WINDOW=86400

def observe(c, chat, message, signals, key, now):
    c.execute('DELETE FROM signal_memory WHERE seen <= ?', (now-WINDOW,))
    author=message.get('from',{}).get('id')
    if key is None or type(author) is not int:
        return {'prior_signals':0,'pattern':'unavailable'}
    token=hmac.new(key,f'{chat}:{author}'.encode(),hashlib.sha256).hexdigest()
    count=c.execute('SELECT count(*) FROM signal_memory WHERE chat=? AND actor=? AND seen>? AND seen<=?',(chat,token,now-WINDOW,now)).fetchone()[0]
    if signals:
        c.execute('INSERT INTO signal_memory VALUES(?,?,?,?)',(chat,token,message['message_id'],now))
    return {'prior_signals':count,'pattern':'repeated_review_signals' if signals and count>=2 else 'not_established'}
