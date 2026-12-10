"""Post-score diagnosis of exact swaps on already-open development validation."""
from concurrent.futures import ProcessPoolExecutor
from statistics import mean

from sklearn.metrics import f1_score

from scripts import study_feedback_plan_revision as study

DEST = study.OUT/'swap_diagnosis'
TOLERANCE = 1e-12


def measure(case):
    base = study.base
    cid = case['id']
    configurations = case['actions'] + base.read(study.screen.DEST/'protocol.json')['extras'][cid]
    actions = {a['id']:a for a in configurations}
    X,y,split,_ = base.bundle(case)
    tr, va = split['dev_indices'], split['test_indices']
    choices = base.read(study.OUT/cid/'selection.json')
    scores = {}
    def value(aid):
        if aid not in scores:
            point = study.point(cid,aid)
            cfg = base.decode_config(actions[aid]['config'],base.get_registry())
            pred = base.studio.fit(cfg,X,y,tr,va,scores=True)
            scores[aid] = dict(cv=point['values']['macro_f1'],cutoff=point['cutoff'],
                               validation=float(f1_score(y.iloc[va],pred>=point['cutoff'],average='macro')))
        return scores[aid]
    swaps = {}
    for arm in study.ARMS:
        receipt = base.read(study.OUT/cid/arm/f'{study.STAGE}.json')
        original = choices['original']['actions'][16:]
        revised = choices[arm]['actions'][16:]
        winner = choices[arm]['winner']
        value(winner)
        pairs = []
        for removed, added in zip(original,revised,strict=True):
            if added!=removed:
                new,old = value(added),value(removed)
                pairs.append(dict(added=added,removed=removed,cv_gain=new['cv']-old['cv'],
                                  validation_gain=new['validation']-old['validation'],
                                  validation_vs_winner=new['validation']-value(winner)['validation']))
        expected = {(c['remove'],c['add']) for c in (receipt['accepted'] or {'changes':[]})['changes']}
        base.require({(r['removed'],r['added']) for r in pairs}==expected,'Slot mapping differs')
        swaps[arm]=pairs
    record = dict(case=cid,swaps=swaps,scores=scores)
    base.lock(DEST/f'{cid}.json',record)
    return record


def run():
    base = study.base
    sealed = base.read(study.OUT/'selection_lock.json')
    base.verify_hashes(study.OUT,sealed['files'])
    result = base.read(study.OUT/'results.json')
    base.require(result['selection_sha']==base.sha(study.OUT/'selection_lock.json'),'Results do not match lock')
    with ProcessPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(measure,base.read_protocol()['cases']))
    by_case = {r['case']:r for r in result['rows']}
    summary = {}
    for arm in study.ARMS:
        pairs = [p for r in records for p in r['swaps'][arm]]
        for r in records:
            winner = by_case[r['case']]['arms'][arm]
            base.require(abs(r['scores'][winner['winner']]['validation']-winner['validation'])<TOLERANCE,
                         'Fitting the selected winner did not reproduce the recorded validation')
        summary[arm] = dict(replaced=len(pairs),greater_than_removed=sum(p['validation_gain']>TOLERANCE for p in pairs),
                            tied_removed=sum(abs(p['validation_gain'])<=TOLERANCE for p in pairs),
                            below_removed=sum(p['validation_gain']< -TOLERANCE for p in pairs),
                            greater_than_winner=sum(p['validation_vs_winner']>TOLERANCE for p in pairs),
                            cases_with_addition_above_winner=sum(any(p['validation_vs_winner']>TOLERANCE for p in r['swaps'][arm]) for r in records),
                            mean_delta_vs_removed=mean(p['validation_gain'] for p in pairs))
    base.lock(DEST/'summary.json',dict(scope='Post-score, exploratory only. Every swap uses its original CV-selected cutoff.',
              results_sha=base.sha(study.OUT/'results.json'),by_arm=summary))
    print(summary)


if __name__=='__main__':
    run()
