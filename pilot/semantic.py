"""Optional evidence-bound semantic triage. Provider must be explicitly injected."""
import re

def enrich(message, assessment, provider=None):
    text=message.get('text','')
    if not isinstance(text,str) or not text.strip(): return assessment
    # Replies without a local signal can contain indirect abuse; do not assume safe.
    route=bool(assessment.get('signals') or message.get('reply_to_message') or re.search(r'[«»“”"!?]',text))
    if not route: return assessment
    result={**assessment,'semantic_status':'unavailable'}
    if provider is None: return result
    reply=message.get('reply_to_message') or {}
    context=reply.get('text','') if isinstance(reply,dict) else ''
    if not isinstance(context,str): context=''
    try:
        if len(text)>4000 or len(context)>4000: return {**result,'semantic_status':'oversize'}
        output=provider({'text':text,'reply_text':context})
        if not isinstance(output,dict) or set(output)!={'kind','evidence','confidence'}: raise ValueError()
        kind, evidence, confidence=(output[k] for k in ('kind','evidence','confidence'))
        if kind not in ('possible_abuse','possible_threat','uncertain','no_signal') or confidence not in ('low','medium','high'): raise ValueError()
        if not isinstance(evidence,str) or len(evidence)>500 or (evidence and evidence not in text): raise ValueError()
        if kind in ('possible_abuse','possible_threat') and not evidence.strip(): raise ValueError()
        signals=list(assessment.get('signals',[]))
        if kind in ('possible_abuse','possible_threat'):
            signal='explicit_threat' if kind=='possible_threat' else 'semantic_abuse'
            if signal not in signals: signals.append(signal)
        return {**result,'semantic_status':'evaluated','semantic_kind':kind,'semantic_confidence':confidence,'signals':signals,'assessment':'review_needed' if signals else assessment['assessment'],'recommendation':'human_review' if signals else assessment['recommendation']}
    except Exception:
        return {**result,'semantic_status':'invalid_or_failed'}
