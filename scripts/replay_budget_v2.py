"""Fit on calibration only; retrospective holdout diagnostics, no API calls."""
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.budget_v2.guard import estimate, quote, MODEL
from scripts.analyze_budget_revision import quality_threshold

BASE = ROOT/'artifacts/week7/budget_revision_v2'
SOURCE = ROOT/'artifacts/week7/grounded_budget_final_v3/conclusions.json'
CONFIG = {'model': {'id': MODEL, 'context': 58192, 'input': .25, 'output': 2.}, 'max_output_tokens': 4000}


def records(case):
    folder=ROOT/case['folder']
    decisions=[json.loads(l) for l in (folder/'decisions.jsonl').read_text().splitlines() if l]
    by_id={d['decision_id']: d for d in decisions if d.get('messages') and d.get('decision_id')}
    calls=[json.loads(l) for l in (folder/'api_calls.jsonl').read_text().splitlines() if l]
    out=[]
    for call in calls:
        if call.get('status')!='response':continue
        d=by_id[call['decision_id']]
        assert call['prompt_tokens']==d['prompt_tokens']
        out.append((call,d))
    assert len(out)<=len(case['curve'])-1, (case['case_id'],len(out),len(case['curve']))
    indices=case.get('response_curve_indices',list(range(1,len(out)+1)))
    assert len(indices)==len(out) and indices==sorted(set(indices))
    assert all(case['curve'][i]['calls']==i for i in indices)
    return out


def main():
    BASE.mkdir(parents=True, exist_ok=True)
    data=json.loads(SOURCE.read_text())
    profile={'version':'input-estimate-v2','model':MODEL,'encoding':'o200k_base','overhead_tokens':0,
             'scope':'empirical calibration maximum residual, not guaranteed provider token count'}
    residuals=[];source_hashes={}
    for c in data['calibration']:
        for call,d in records(c):
            residuals.append(call['prompt_tokens']-estimate(d['messages'],d['response_schema'],profile)['local_tokens'])
        p=ROOT/c['folder']/'decisions.jsonl';source_hashes[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
    profile.update(overhead_tokens=max(0,max(residuals)),calibration_responses=len(residuals),source_sha256=source_hashes)
    (BASE/'input_profile.json').write_text(json.dumps(profile,indent=2)+'\n')
    cases=[];quotes=[]
    for role in ('calibration','validation'):
        for c in data[role]:
            floor=0.;previous=0.;steps=[];under=[]
            responses=records(c)
            indices=c.get('response_curve_indices',list(range(1,len(responses)+1)))
            for (call,d),idx in zip(responses,indices):
                point=c['curve'][idx]
                previous=c['curve'][idx-1]['upper_usd']
                q=quote(d['messages'],d['response_schema'],CONFIG,profile)
                floor=max(floor,previous+q['reserved_usd'])
                if call['prompt_tokens']>q['input_tokens_reserved']:under.append(call['decision_id'])
                steps.append({**point,'admission_cap_usd':floor,'request_reservation_usd':q['reserved_usd'],
                              'input_estimate':q['input_tokens_reserved'],'actual_input':call['prompt_tokens'],
                              'actual_output':call['completion_tokens']})
                quotes.append(q['reserved_usd']);previous=point['upper_usd']
            threshold=quality_threshold(c)
            first=next((s for s in steps if threshold is not None and s['best_cv']+1e-12>=threshold),None)
            cases.append({'case_id':c['case_id'],'group':c['group'],'role':role,'censored':c['censored'],
                          'quality_threshold':threshold,'first_quality':first,'steps':steps,'input_underestimates':under,
                          'unreplayed_tail':[p for i,p in enumerate(c['curve']) if i>0 and i not in indices]})
    groups=[]
    for g in sorted({c['group'] for c in cases}):
        cs=[c for c in cases if c['group']==g and c['role']=='calibration']
        # Exact empirical breakpoints, not a dollar padding or invented percentile.
        levels=sorted({0.}|{c['first_quality']['admission_cap_usd'] for c in cs if c['first_quality']})
        frontier=[{'cap_usd':b,'hits':sum(c['first_quality'] is not None and c['first_quality']['admission_cap_usd']<=b+1e-12 for c in cs),'n':len(cs)} for b in levels]
        complete=all(c['first_quality'] is not None for c in cs)
        # This candidate preserves all calibration successes; not a general population guarantee.
        candidate=math.ceil(levels[-1]*1000-1e-10)/1000 if complete else None
        groups.append({'group':g,'frontier':frontier,'candidate_cap_usd':candidate,
                       'candidate_rule':'smallest millidollar cap retaining all observed calibration quality milestones; no additive margin',
                       'quality_complete':complete})
    result={'status':'offline_candidates_not_live_validated','output_limit_unchanged':4000,
            'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(), 'profile':profile,
            'request_reservation_min':min(quotes),'request_reservation_median':statistics.median(quotes),
            'request_reservation_max':max(quotes),'cases':cases,'groups':groups,
            'new_policy_activated':False}
    (BASE/'replay.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('profile','cases')},indent=2))
    print('underestimates:',{role:sum(len(c['input_underestimates']) for c in cases if c['role']==role) for role in ('calibration','validation')})

if __name__=='__main__':main()
