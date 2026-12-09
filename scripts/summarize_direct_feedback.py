"""Diagnose candidate coverage and generalization for the sealed development study."""
from collections import Counter
from statistics import mean

from scripts.study_direct_feedback import ARMS, OUT, read, require, sha, write_json_atomic


def summarize():
    study=read(OUT/'results.json')
    require(study['selection_sha']==sha(OUT/'selection_lock.json'),'Unexpected selection lock')
    pairs=[]
    reasons=Counter()
    forecast=Counter()
    calls=charged=usage=0
    for case in study['results']:
        rows=case['methods']
        paths={arm:read(OUT/case['id']/arm/'selection.json') for arm in ARMS}
        fb,blind=rows['feedback'],rows['blind']
        delta=fb['validation']-blind['validation']
        if fb['winner']==blind['winner']:
            require(fb['cv']==blind['cv'] and abs(delta)<1e-12,'Same winner differs')
            reason='same_winner'
        elif blind['winner'] in paths['feedback']['actions'] and delta < -1e-12:
            reason='blind_winner_seen_but_cv_selected_another'
        elif delta < -1e-12:
            reason='blind_winner_untried'
        else:
            reason='different_winner_win_or_tie'
        reasons[reason]+=1
        forecast.update(o['outcome'] for o in paths['feedback']['outcomes'])
        for m in rows.values():
            calls+=m['calls']
            charged+=m['charged']
            usage+=m['usage']
        pairs.append(dict(case=case['id'],cv_delta=fb['cv']-blind['cv'],validation_delta=delta,
                          feedback_winner=fb['winner'],blind_winner=blind['winner'],
                          blind_winner_seen=blind['winner'] in paths['feedback']['actions'],
                          shared_actions=len(set(paths['feedback']['actions']) & set(paths['blind']['actions'])),diagnosis=reason))
    return dict(results_sha=sha(OUT/'results.json'),cases=pairs,means={arm:mean(c['methods'][arm]['validation']
                for c in study['results']) for arm in ARMS},mean_cv_delta=mean(p['cv_delta'] for p in pairs),
                reasons=dict(reasons),forecasts=dict(forecast),calls=calls,usage_usd=round(usage,9),charged_usd=round(charged,9),
                max_session_charge=max(m['charged'] for c in study['results'] for m in c['methods'].values()))


if __name__=='__main__':
    summary=summarize()
    write_json_atomic(OUT/'diagnosis.json',summary)
    print({k:v for k,v in summary.items() if k!='cases'})
