"""Pure shadow-mode decision policy. Signals never establish guilt."""
def decide(assessment, memory):
    signals=set(assessment.get('signals', []))
    reasons=[]
    priority='none'
    if 'explicit_threat' in signals:
        priority='urgent_review'; reasons.append('threat_signal_unverified')
    elif signals:
        priority='review'; reasons.append('language_signal_unverified')
    if signals and memory.get('pattern')=='repeated_review_signals':
        reasons.append('repeated_signals_not_confirmed')
    if assessment.get('context')!='known_reply' and signals:
        reasons.append('context_incomplete')
    return {'policy_version':'0.4','priority':priority,'reasons':reasons,
            'finding':'unverified' if signals else 'not_established',
            'allowed_action':'none','requires_human_review':bool(signals)}
