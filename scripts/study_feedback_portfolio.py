"""Paired Studio 079 and portfolio evaluation. Freeze, search, seal, then score."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import fcntl
from pathlib import Path
from statistics import mean
from unittest.mock import patch

import numpy as np
from sklearn.metrics import f1_score

from scripts import feedback_portfolio as policy
from scripts import portfolio_data as data
from scripts import studio_five_methods as old
from scripts.attainable_target_gate import verify_hashes
from scripts.feedback_threshold_guard import lock
from scripts.grounded_runtime.budget import spend
from scripts.grounded_suite import read, require, sha
from scripts.run_budget_calibration import read_rows
from scripts.verify_published_targets import split_fingerprint

OUT, ROOT = data.OUT, data.legacy.ROOT
ARMS = ('studio','feedback','blind')
STAGES = old.archived.STAGES
EPS = 1e-12
MODEL_PATH = ROOT/'configs/selected_llm_v4.json'
MODEL_RECORD = read(MODEL_PATH)
MODEL = MODEL_RECORD['model']
PROFILE = MODEL_RECORD['input_profile']
RETIRED = OUT/'retired_model'
HOLD = float(spend(read_rows(RETIRED/'votes_42/search_after_8.jsonl')))
FIRST = OUT/'first_pass'
INTERRUPTED = OUT/'glass_137/feedback'
TRUNCATED = INTERRUPTED/'truncated'
STAGE = 'search_after_16'


def extra_receipts(folder):
    if folder != INTERRUPTED:
        return []
    ledger = TRUNCATED/(STAGE+'.jsonl')
    event = read(TRUNCATED/(STAGE+'.json'))
    rows = read_rows(ledger)
    require(sha(ledger)==event['ledger_sha256'] and len(rows)==1 and event['accepted'] is None
            and rows[0]['finish_reason']=='length' and rows[0]['completion_tokens']==rows[0]['reasoning_tokens']==950
            and 'raw' not in event['attempts'][0], 'Only an empty truncated response qualifies')
    return rows


def freeze():
    require(not (OUT/'protocol.json').exists(),'Existing protocol')
    data.legacy.frozen()
    cases = [data.case(n,s) for n in data.SOURCES for s in data.legacy.SEEDS]
    for n in data.SOURCES:
        tests = np.concatenate([data.partitions(n,s)[3] for s in data.legacy.SEEDS])
        require(sorted(tests)==list(range(len(data.load(n)[0]))),'Outer tests overlap or omit observations')
    original = read(RETIRED/'protocol.json')
    require(cases == original['cases'] and HOLD > 0, 'Changed cohorts or missing hold')
    before = read(FIRST/'protocol.json')
    require(before['cases']==cases and before['model']==MODEL and not list(OUT.glob('*/test_predictions.json')),
            'Unable to extend locked protocol')
    verify_hashes(OUT,read(FIRST/'status.json')['files'])
    extra_receipts(INTERRUPTED)
    files = [MODEL_PATH, *[f for d in (FIRST,RETIRED,TRUNCATED) for f in d.rglob('*') if f.is_file()], Path(__file__),Path(policy.__file__),Path(data.__file__),Path(policy.direct.__file__),
             data.legacy.OUT/'protocol.json',ROOT/'artifacts/feedback_portfolio_development/screen.json',
             *[data.archive(n) for n in data.SOURCES]]
    lock(OUT/'protocol.json',dict(date='2026-12-12',cases=cases,arms=list(ARMS),
        sources={k:dict(url='https://archive.ics.uci.edu/static/public/'+v[0]+'.zip',label=v[1],rows=v[2])
                 for k,v in data.SOURCES.items()},
        trial_budget=24,model=MODEL,profile=PROFILE,
        amendment='GPT-5 mini HTTP 404 before first result. All three arms run GPT-5.4 nano low. '
                  'Retain the unresolved reservation against the first Studio case. Same data, criteria, prompts and folds.',
        initial_hold=HOLD,max_usd=round(sum(c['cap']*len(ARMS) for c in cases),6),
        recovery='First pass failed completion. Supplemental only. Reissue exactly the empty glass_137 feedback '
                 'after 16 once with 2400 output tokens and unchanged messages. Charge both. No valid action repeated. '
                 'Report both complete triplets without the repair and leave-one-dataset-out sensitivity.',
        primary='Mean within-dataset paired macro-F1 on disjoint test folds, then equal weight per dataset. '
                'Both comparisons require >=0.002 gain, >=4/6 positive datasets, more wins than losses '
                'and all 54 sessions complete within caps. Ties within 1e-12. No new attempts or deletions.',
        split='Three grouped outer folds. Each repeat of inner OOF validation uses the same groups. '
              'Combine corrected SPECTF train/test before splitting. Keep equivalent tic-tac-toe boards together.',
        design='Same 40 configs, eight warmups, 2x8 more, three GPT calls, same data and v4 cap per arm. '
               '079 uses its product threshold. Portfolio arms allocate four families twice, then choose five families. '
               'Only CV measurements are hidden in blind. Same within-family and threshold tuning via repeated OOF. '
               'If blending trails best chosen member by >0.03 CV, use that member. Third receipt name threshold '
               'is inherited from transport. Its portfolio choice is the family subset.',
        controls='Score the five highest CV families and the single CV winner from each trajectory separately. '
                 'No extra GPT calls. Include both selected and counterfactual scores. No test predictions before sealing.',
        files={str(f.relative_to(ROOT)):sha(f) for f in files}))
    print('locked',sha(OUT/'protocol.json'),len(cases),flush=True)


def frozen():
    data.legacy.frozen()
    p = read(OUT/'protocol.json')
    verify_hashes(ROOT,p['files'])
    verify_hashes(OUT,read(FIRST/'status.json')['files'])
    before = read(FIRST/'protocol.json')
    for key in ('cases','primary','model','profile','split','controls','design','arms','trial_budget','max_usd'):
        require(p[key]==before[key], 'Prior design changed')
    return p


def decisions(case, arm, folder, actions, measured, labels, predictions, audit):
    points = {k:measured(k) for k in list(actions)[:8]}
    codes = policy.family_codes(actions)
    previous = None
    trace = []
    config = dict(model=MODEL,profile=PROFILE,
                  output_tokens=950,attempts_per_stage=1)
    for stage in STAGES:
        messages,schema = policy.request(actions,points,case['profile'],previous,arm=='feedback')
        extra = extra_receipts(folder)
        current = config
        if extra and stage==STAGE:
            prior = read(TRUNCATED/(STAGE+'.json'))
            require(prior['messages']==messages and prior['schema']==schema,'Cannot change a truncated request')
            current = dict(config,output_tokens=2400)
        event = old.archived.decide(current,dict(id=case['id'],cap_usd=case['cap']-float(spend(extra))),folder,stage,
                                    messages,schema,lambda raw:policy.validate(raw,schema),None,audit)
        plan = event['accepted']
        require(plan is not None,'Decision missing. Retain case and inspect ledger.')
        selected = [codes[c] for c in plan['choice']]
        step = dict(after=len(points),plan=plan,families=selected)
        trace.append(step)
        if len(points)==24:
            break
        pending = policy.pending_by_family(actions,points)
        before = max(p['values']['macro_f1'] for p in points.values())
        batch = [pending[c][i] for i in (0,1) for c in plan['choice']]
        require(len(set(batch))==8 and set(points).isdisjoint(batch),'Invalid family allocation')
        points.update({k:measured(k) for k in batch})
        step.update(batch=batch,prior_best=before,
                    new_batch_best=max(points[k]['values']['macro_f1'] for k in batch))
        previous = plan
    leaders = policy.group_leaders(actions,points)
    keys = [leaders[family] for family in selected]
    winner = policy.select(keys,predictions,labels,points)
    return dict(trial_ids=list(points),trace=trace,selected=winner)


def run_case(case, phase):
    folder = OUT/case['id']
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'.worker.lock').open('a') as handle:
        fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        search(case,phase,folder)


def search(case, phase, folder):
    audit = phase=='seal'
    _,_,dev,test,train,labels,folds = data.partitions(case['dataset'],case['seed'])
    require(case['split']==split_fingerprint([dev,test,folds]),'Data split changed')
    actions = {a['id']:a for a in case['actions']}
    predictions, curves = {}, {}
    cache = folder/'oof'
    cache.mkdir(exist_ok=True)

    def curve(key):
        if key not in curves:
            path = cache/(key+'.npy')
            if not path.exists():
                require(not audit,'Missing OOF data')
                pred = policy.crossfit(actions[key],train,labels,folds)
                temp = path.with_suffix('.tmp.npy')
                np.save(temp,pred,allow_pickle=False)
                temp.replace(path)
            predictions[key] = np.load(path,allow_pickle=False)
            curves[key] = policy.curve(labels,predictions[key])
        return curves[key]

    def measured(key):
        return old.studio.choose_point(curve(key),data.legacy.OBJECTIVE)

    if phase=='warmup':
        for key in list(actions)[:8]:
            measured(key)
        return
    for arm in ARMS:
        target = folder/arm
        target.mkdir(exist_ok=True)
        if arm=='studio':
            hold = HOLD if case['id']=='votes_42' else 0.
            adjusted = dict(case,cap=round(case['cap']-hold,9))
            with patch.dict(old.studio.POLICY,model=MODEL,input_profile=PROFILE):
                record = old.evaluate_arm(adjusted,'feedback',target,curve,audit)
            record['selected'] = dict(members=[record['winner']],cutoff=record['product_cutoff'])
            require(record['stop']=='complete','079 stopped. Retain case and inspect ledger.')
        else:
            record = decisions(case,arm,target,actions,measured,labels,predictions,audit)
        points = {k:measured(k) for k in record['trial_ids']}
        require(len(points)==24 and len(record['trial_ids'])==24,'Incomplete search')
        ranked = policy.top_families(actions,points)
        record['top_five'] = policy.select(ranked[:5],predictions,labels,points)
        record['single'] = dict(members=ranked[:1],cutoff=points[ranked[0]]['cutoff'])
        receipts = [r for stage in STAGES for r in read_rows(target/(stage+'.jsonl'))]
        require(len(receipts)==3 and all(r['status']=='response' for r in receipts)
                and float(spend(receipts))<=case['cap'],'Unresolved receipt or cap exceeded')
        prior = HOLD if arm=='studio' and case['id']=='votes_42' else 0.
        receipts.extend(extra_receipts(target))
        record.update(usage=float(spend(receipts,False)),charged=float(spend(receipts))+prior,prior_hold=prior)
        require(record['charged']<=case['cap'],'Case cap including hold exceeded')
        if audit:
            require((target/'selection.json').is_file(),'Missing selection')
        lock(target/'selection.json',record)
        print(case['id'],arm,phase,flush=True)


def seal(p):
    files = [f for c in p['cases'] for f in (OUT/c['id']).rglob('*')
             if f.suffix in {'.json','.jsonl','.npy'} and f.name!='test_predictions.json']
    lock(OUT/'selection_lock.json',dict(protocol=sha(OUT/'protocol.json'),
         files={str(f.relative_to(OUT)):sha(f) for f in sorted(files)}))


def evaluate(case):
    folder = OUT/case['id']
    X,y,dev,test,_,_,folds = data.partitions(case['dataset'],case['seed'])
    require(case['split']==split_fingerprint([dev,test,folds]),'Partition drift')
    actions = {a['id']:a for a in case['actions']}
    scores = {}
    def metric(choice):
        for key in choice['members']:
            if key not in scores:
                cfg = old.decode_config(actions[key]['config'],old.get_registry())
                scores[key] = old.studio.fit(cfg,X,y,dev,test,scores=True)
                require(np.isfinite(scores[key]).all(),'Invalid predictions')
        prediction = policy.average(choice['members'],scores) >= choice['cutoff']
        return float(f1_score(y.iloc[test],prediction,average='macro'))
    arms = {}
    for arm in ARMS:
        r = read(folder/arm/'selection.json')
        arms[arm] = dict(test=metric(r['selected']),top_five=metric(r['top_five']),single=metric(r['single']),
                         members=r['selected']['members'],cutoff=r['selected']['cutoff'],
                         usage=r['usage'],charged=r['charged'])
    lock(folder/'test_predictions.json',dict(indices=test.tolist(),labels=y.iloc[test].tolist(),
         scores={k:s.tolist() for k,s in scores.items()}))
    return dict(case=case['id'],dataset=case['dataset'],arms=arms)


def comparison(rows, other):
    gains = [r['arms']['feedback']['test']-r['arms'][other]['test'] for r in rows]
    by_data = {name:mean(g for g,r in zip(gains,rows,strict=True) if r['dataset']==name) for name in data.SOURCES}
    wins, losses = sum(g>EPS for g in gains), sum(g< -EPS for g in gains)
    positive = sum(x>EPS for x in by_data.values())
    gain = mean(by_data.values())
    return dict(delta=gain,by_dataset=by_data,positive=positive,wins=wins,ties=len(rows)-wins-losses,losses=losses,
                passed=gain>=.002 and positive>=4 and wins>losses)


def score(p):
    record = read(OUT/'selection_lock.json')
    require(record['protocol']==sha(OUT/'protocol.json'),'Selection lock mismatch')
    verify_hashes(OUT,record['files'])
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(evaluate,p['cases']))
    require(len(rows)==18,'Expected 18 complete triplets')
    comparisons = {a:comparison(rows,a) for a in ('blind','studio')}
    summary = {a:{k:mean(r['arms'][a][k] for r in rows) for k in ('test','top_five','single')} for a in ARMS}
    result = dict(selection_sha=sha(OUT/'selection_lock.json'),summary=summary,comparisons=comparisons,
                  passed=False,first_pass_complete=False,
                  supplemental_passed=all(v['passed'] for v in comparisons.values()),rows=rows)
    lock(OUT/'results.json',result)
    print(summary, comparisons,flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['freeze','warmup','search','seal','score'])
    parser.add_argument('--case')
    args = parser.parse_args()
    if args.phase=='freeze':
        freeze()
    elif args.phase=='score':
        score(frozen())
    else:
        protocol = frozen()
        cases = protocol['cases']
        if args.case:
            require(args.phase in ('warmup','search'),'Cannot seal a subset')
            cases = [c for c in cases if c['id']==args.case]
            require(len(cases)==1,'Unknown case')
        if args.phase!='seal':
            require(not (OUT/'selection_lock.json').exists(),'Already sealed')
        with ProcessPoolExecutor(max_workers=min(5,len(cases))) as pool:
            jobs = [pool.submit(run_case,c,args.phase) for c in cases]
            for job in jobs:
                job.result()
        if args.phase=='seal':
            seal(protocol)
