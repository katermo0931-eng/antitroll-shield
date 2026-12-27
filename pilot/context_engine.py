"""Conservative contextual triage with observation/hypothesis separation.
No inferred intent is a finding; no raw message text is returned or persisted.
"""
import re, unicodedata
PATTERNS = {
 'direct_insult': r'\b(?:you are an idiot|you are stupid|ты идиот|ты дурак)\b',
 'explicit_threat': r'\b(?:i will kill you|я тебя убью)\b',
}
BARE = r'^(?:идиот|дурак|idiot|moron)[\s.!?…]*$'
SELF = r'\b(?:я идиот|я дурак|i am an idiot|i\x27m an idiot)\b'
QUOTE = re.compile(r'«[^»]*»|“[^”]*”|"[^"\n]*"')
REPORT = r'\b(?:сказал[аи]?|написал[аи]?|назвал[аи]?|said|wrote|called)\b'

def assess(message, reply_known=False):
    text=message.get('text')
    if not isinstance(text,str) or not text.strip():
        return {'assessment':'unassessed','signals':[],'recommendation':'none','context':'missing_text'}
    normalized=unicodedata.normalize('NFKC',text).casefold().strip()
    observations=[]; hypotheses=[]; signals=[]
    # Never suppress threat signals based on quoting or reported speech.
    if re.search(PATTERNS['explicit_threat'],normalized):
        signals.append('explicit_threat'); observations.append('threat_phrase')
    # A reported quotation is not a direct insult by its reporter. Keep provenance.
    reported=bool(re.search(REPORT,normalized))
    outside=QUOTE.sub(' ',normalized) if reported else normalized
    if reported and re.search(PATTERNS['direct_insult'],normalized) and not re.search(PATTERNS['direct_insult'],outside):
        observations.append('reported_insult_quote')
    if re.search(PATTERNS['direct_insult'],outside):
        signals.append('direct_insult'); observations.append('second_person_insult_phrase')
        hypotheses.append({'kind':'targeted_insult','confidence':'medium'})
    elif re.fullmatch(BARE,normalized):
        observations.append('standalone_insult_word')
        if reply_known:
            signals.append('direct_insult'); hypotheses.append({'kind':'targeted_insult','confidence':'medium'})
        else:
            signals.append('ambiguous_insult'); hypotheses.append({'kind':'targeted_insult','confidence':'low'})
    elif re.search(SELF,normalized):
        observations.append('self_reference')
    return {'assessment':'review_needed' if signals else 'no_signal','signals':signals,
            'recommendation':'human_review' if signals else 'none',
            'context':'known_reply' if reply_known else 'insufficient_context',
            'observations':observations,'hypotheses':hypotheses}
