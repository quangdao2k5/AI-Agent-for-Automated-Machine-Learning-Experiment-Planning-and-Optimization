"""Matched development experiment on revising a common GPT plan after 16 trials."""
import argparse
import fcntl
import json
from pathlib import Path
from statistics import mean

from sklearn.metrics import f1_score

from scripts import screen_registry_headroom as screen
from scripts import study_direct_feedback as base
from scripts.feedback_direct_batch import observation
from scripts.grounded_runtime.budget import amount, spend

OUT = base.ROOT / 'artifacts/feedback_plan_revision'
ARMS = ('blind', 'feedback')
STAGE = base.transport.STAGES[0]
MAX_REPLACEMENTS = 2
DELTA = .002


def request(profile, actions, prefix, draft, observations):
    replacements = [a for a in actions if a not in prefix and a not in draft]
    def option(values):
        return dict(type='string', enum=list(values))
    def obj(fields):
        return dict(type='object', properties=fields, required=list(fields), additionalProperties=False)
    swap = obj(dict(remove=option(draft), add=option(replacements)))
    schema = obj(dict(changes=dict(type='array', items=swap, maxItems=MAX_REPLACEMENTS),
                      evidence_id=option(prefix), observed_macro_f1=dict(type=['number', 'null']),
                      explanation=dict(type='string')))
    # Include the complete execution parameters for the extra registry draws as well.
    menu = {aid: {k: a['config'][k] for k in ('model_id', 'hyperparameters', 'preprocessing', 'class_weight')}
            for aid, a in actions.items()}
    payload = dict(data=profile, completed=prefix, proposed_final_eight=draft, configs=menu,
                   results=observations)
    instruction = ('You are revising the final 8 trials of a 24-trial tabular ML search for maximum macro-F1. '
        'Keep the proposed batch or replace at most two entries. Each replacement uses one unique new ID. '
        'Preserve broad exploration if evidence is weak. When scores are provided, examine repeat variability, '
        'class errors and consistency within families. Change a slot only if another configuration has a credible '
        'advantage over that slot. Earlier scores are development CV. Unknown configurations have no measured score. '
        'When scores are hidden, base your changes or decision to keep on data shape and hyperparameters. '
        'Cite one completed ID, copy its displayed macro_f1 if available, otherwise return null. '
        'Explain the decision in one or two sentences. An empty changes list keeps the plan.')
    return [dict(role='system', content=instruction),
            dict(role='user', content=json.dumps(payload, separators=(',', ':')))], schema


def apply_revision(raw, actions, prefix, draft, observations):
    plan = json.loads(raw)
    base.require(set(plan) == {'changes','evidence_id','observed_macro_f1','explanation'}, 'Invalid response fields')
    changes = plan['changes']
    base.require(isinstance(changes, list) and len(changes) <= MAX_REPLACEMENTS, 'Invalid revision count')
    batch = list(draft)
    for change in changes:
        base.require(set(change) == {'remove', 'add'}, 'Invalid replacement')
        old, new = change['remove'], change['add']
        base.require(old in draft and old in batch and new in actions and new not in prefix
                     and new not in draft and new not in batch, 'Invalid replacement IDs')
        batch[batch.index(old)] = new
    basis = plan['evidence_id']
    base.require(basis in prefix and isinstance(plan['explanation'], str) and plan['explanation'].strip(),
                 'Missing decision basis')
    cited = plan['observed_macro_f1']
    correct = (cited is None if observations is None else
               type(cited) in (int,float) and abs(cited-observations[basis]['macro_f1']) < 1e-8)
    base.require(correct, 'Citation differs from visible evidence')
    return batch, plan


def shared(case):
    original = base.OUT / case['id'] / 'blind'
    receipt = base.read(original / 'selection.json')
    prefix, draft = receipt['actions'][:16], receipt['actions'][16:]
    for step, expected in ((8, prefix[8:]), (16, draft)):
        decision = base.read(original / f'search_after_{step}.json')
        base.require(decision['accepted']['batch'] == expected, 'Archived blind plan mismatch')
    base.require(len(prefix) == 16 and len(draft) == 8 and len(set(prefix+draft)) == 24, 'Invalid common plan')
    return prefix, draft, receipt['charged_usd']


def point(case_id, aid):
    paths = (base.OUT/case_id/'cv', base.OUT/'coverage'/case_id, screen.DEST/case_id)
    return next(base.read(folder/f'{aid}.json') for folder in paths if (folder/f'{aid}.json').exists())


def dependencies():
    paths = [Path(__file__), Path(screen.__file__), base.OUT/'protocol.json', base.OUT/'selection_lock.json',
             base.OUT/'coverage.json', screen.DEST/'protocol.json', screen.DEST/'lock.json',
             *(base.OUT/'coverage').glob('*/*.json')]
    return {str(p.relative_to(base.ROOT)):base.sha(p) for p in paths}


def verify_sources():
    for folder, name in [(base.OUT, 'selection_lock.json'), (screen.DEST, 'lock.json')]:
        base.verify_hashes(folder, base.read(folder/name)['files'])


def search(case, actions, audit):
    prefix, draft, previous_charge = shared(case)
    observed = {aid:observation(point(case['id'],aid)) for aid in prefix}
    result = {}
    for arm in ('original', *ARMS):
        batch, valid, usage, charged = draft, True, 0., 0.
        if arm in ARMS:
            visible = observed if arm == 'feedback' else None
            messages, schema = request(case['profile'], actions, prefix, draft, visible)
            def check(raw):
                return apply_revision(raw, actions, prefix, draft, visible)
            folder = OUT/case['id']/arm
            folder.mkdir(parents=True, exist_ok=True)
            remaining = amount(case['cap_usd']) - amount(previous_charge)
            config = dict(model=base.studio.POLICY['model'], profile=base.studio.POLICY['input_profile'],
                          output_tokens=1100, attempts_per_stage=1)
            decision = base.transport.decide(config, dict(case,cap_usd=float(remaining)), folder,
                                              STAGE, messages, schema, check, draft, audit)
            rows = base.read_rows(folder/f'{STAGE}.jsonl')
            base.require(len(rows)==1 and rows[0]['status']=='response', 'Provider receipt unresolved; stop run')
            batch, valid = decision['selected'], decision['accepted'] is not None
            usage, charged = float(spend(rows,False)), float(spend(rows))
            base.require(amount(previous_charge) + spend(rows) <= amount(case['cap_usd']), 'Case cap exceeded')
        trials = prefix + batch
        base.require(len(set(trials)) == 24, 'Expected exactly 24 trials')
        measurements = {aid:point(case['id'],aid) for aid in trials}
        winner = max(trials, key=lambda aid:measurements[aid]['values']['macro_f1'])
        best = measurements[winner]
        result[arm] = dict(actions=trials, accepted=valid, changes=len(set(batch)-set(draft)),
                           winner=winner, cv=best['values']['macro_f1'], cutoff=best['cutoff'],
                           usage_usd=usage, charged_usd=charged, prefix_charge_usd=previous_charge)
    base.lock(OUT/case['id']/'selection.json', result)


def score(cases, menus):
    seal = base.read(OUT/'selection_lock.json')
    base.require(seal['protocol']==base.sha(OUT/'protocol.json'), 'Policy changed')
    base.verify_hashes(OUT,seal['files'])
    rows = []
    for case in cases:
        cid = case['id']
        actions = {a['id']:a for a in case['actions']+menus[cid]}
        choices = base.read(OUT/cid/'selection.json')
        X,y,split,_ = base.bundle(case)
        tr,va = split['dev_indices'], split['test_indices']
        predictions = {}
        for arm, r in choices.items():
            aid = r['winner']
            if aid not in predictions:
                config = base.decode_config(actions[aid]['config'],base.get_registry())
                predictions[aid] = base.studio.fit(config,X,y,tr,va,scores=True)
            r['validation'] = float(f1_score(y.iloc[va],predictions[aid]>=r['cutoff'],average='macro'))
        base.lock(OUT/cid/'predictions.json',dict(indices=va.tolist(),labels=y.iloc[va].tolist(),
                  scores={a:s.tolist() for a,s in predictions.items()}))
        rows.append(dict(case=cid,dataset=case['name'],arms=choices))
    def diff(r):
        return r['arms']['feedback']['validation'] - r['arms']['blind']['validation']
    deltas = [diff(r) for r in rows]
    by_dataset = {name:mean(diff(r) for r in rows if r['dataset']==name) for name in base.NAMES}
    valid = sum(r['arms'][arm]['accepted'] for r in rows for arm in ARMS)
    outcome = dict(mean_delta=mean(deltas), by_dataset=by_dataset, accepted=valid,
                   wins=sum(d>1e-12 for d in deltas), ties=sum(abs(d)<=1e-12 for d in deltas),
                   losses=sum(d< -1e-12 for d in deltas),
                   gate=valid==2*len(rows) and mean(deltas)>=DELTA and sum(d>1e-12 for d in by_dataset.values())>=2,
                   incremental_usage=sum(r['arms'][arm]['usage_usd'] for r in rows for arm in ARMS),
                   incremental_budget=sum(r['arms'][arm]['charged_usd'] for r in rows for arm in ARMS))
    base.lock(OUT/'results.json',dict(rows=rows,summary=outcome,selection_sha=base.sha(OUT/'selection_lock.json')))
    print(outcome)


def run(phase, only_case):
    cases = base.read_protocol()['cases']
    menus = base.read(screen.DEST/'protocol.json')['extras']
    verify_sources()
    if phase == 'freeze':
        base.lock(OUT/'protocol.json',dict(files=dependencies(),cases=[c['id'] for c in cases],
                  phase='Exploratory development on nested validation already seen in 080; no independent test.',
                  design='Common 16 completed trials and prior eight blind proposals. Same 56 configs, one identical revision request per arm except first 16 measurements, up to 2 swaps, no retry. Invalid output keeps shared draft and fails gate.',
                  scoring='Earliest highest CV / cutoff as measured. Lock all choices before validation. Show unchanged draft as third comparator. No new charge for either reused request.',
                  gate=dict(min_mean=DELTA,min_positive_datasets=2,required_valid_requests=18)))
        return
    base.require(dependencies()==base.read(OUT/'protocol.json')['files'], 'Study inputs changed')
    if phase == 'score':
        score(cases, menus)
        return
    if phase == 'select':
        base.require(not (OUT/'selection_lock.json').exists(),'Selections already locked')
    for case in cases:
        if only_case and case['id']!=only_case:
            continue
        search(case,{a['id']:a for a in case['actions']+menus[case['id']]},phase=='seal')
        print(case['id'],phase,flush=True)
    if phase == 'seal':
        files = [p for c in cases for p in (OUT/c['id']).rglob('*')
                 if p.is_file() and p.name!='predictions.json']
        base.lock(OUT/'selection_lock.json',dict(protocol=base.sha(OUT/'protocol.json'),
                  files={str(p.relative_to(OUT)):base.sha(p) for p in files}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['freeze','select','seal','score'])
    parser.add_argument('--case',choices=[f'{d}_{s}' for d in base.NAMES for s in base.SEEDS])
    args = parser.parse_args()
    if args.case and args.phase!='select':
        parser.error('--case is only valid with select')
    OUT.mkdir(exist_ok=True)
    with (OUT/'.study.lock').open('a') as handle:
        fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run(args.phase,args.case)
