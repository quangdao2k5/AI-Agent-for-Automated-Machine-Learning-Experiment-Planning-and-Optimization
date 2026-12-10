"""Exploratory paired finalist selection on development rows unseen by both GPT arms."""
import argparse
from pathlib import Path
from statistics import mean

import numpy as np
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold

from scripts import study_feedback_plan_revision as study

base = study.base
DEST = study.OUT/'selection_partition'
SEED = 4109


def prepare(case):
    cid = case['id']
    X,y,split,_ = base.bundle(case)
    tr,va = split['dev_indices'],split['test_indices']
    groups = X.groupby(list(X.columns),sort=False,dropna=False).ngroup().to_numpy()
    base.require(set(groups[tr]).isdisjoint(groups[va]),'Search and finalist partitions overlap')
    halves = [va[idx] for _,idx in StratifiedGroupKFold(2,shuffle=True,random_state=SEED).split(
              X.iloc[va],y.iloc[va],groups[va])]
    base.require(set(groups[halves[0]]).isdisjoint(groups[halves[1]]) and
                 sorted(np.concatenate(halves))==sorted(va) and
                 all(set(y.iloc[h])=={0,1} for h in halves),'Invalid selection/assessment split')
    shortlists = {}
    for arm,row in base.read(study.OUT/cid/'selection.json').items():
        points = {a:study.point(cid,a) for a in row['actions']}
        top = sorted(points,key=lambda a:-points[a]['values']['macro_f1'])[:2]
        base.require(top[0]==row['winner'],'Top finalist differs from frozen winner')
        shortlists[arm] = [dict(id=a,cutoff=points[a]['cutoff']) for a in top]
    return dict(case=cid,halves=[h.tolist() for h in halves],shortlists=shortlists)


def measure(case, design, extra, expected):
    cid = case['id']
    X,y,split,_ = base.bundle(case)
    tr,va = split['dev_indices'],split['test_indices']
    actions = {a['id']:a for a in case['actions']+extra}
    halves = [np.flatnonzero(np.isin(va,h)) for h in design['halves']]
    labels = y.iloc[va].to_numpy()
    predictions, results = {}, {}
    for arm, pair in design['shortlists'].items():
        ids = [r['id'] for r in pair]
        for finalist in pair:
            aid = finalist['id']
            if aid not in predictions:
                cfg = base.decode_config(actions[aid]['config'],base.get_registry())
                predictions[aid] = base.studio.fit(cfg,X,y,tr,va,scores=True)>=finalist['cutoff']
        default = f1_score(labels,predictions[ids[0]],average='macro')
        base.require(abs(default-expected[arm]['validation'])<1e-12,'CV-only comparator drifted')
        pooled = np.empty(len(va),dtype=bool)
        choices = []
        for select,assess in (halves,halves[::-1]):
            stats = {aid:float(f1_score(labels[select],predictions[aid][select],average='macro')) for aid in ids}
            winner = max(ids,key=stats.get)  # Stable on ties: keep the CV winner.
            choices.append(dict(scores=stats,winner=winner))
            pooled[assess] = predictions[winner][assess]
        results[arm] = dict(cv_only=float(default),crossfit=float(f1_score(labels,pooled,average='macro')),choices=choices)
    base.lock(DEST/cid/'evidence.json',dict(rows=va.tolist(),labels=labels.tolist(),
              predicted_labels={a:p.tolist() for a,p in predictions.items()},results=results))
    return dict(case=cid,dataset=case['name'],results=results)


def run(phase):
    cases = base.read_protocol()['cases']
    old = base.read(study.OUT/'results.json')
    base.verify_hashes(study.OUT,base.read(study.OUT/'selection_lock.json')['files'])
    protocol = dict(source=base.sha(Path(__file__)),matrix=base.sha(study.OUT/'results.json'),seed=SEED,
                    scope='Exploratory cross-fitting on previously reported development validation. No external test.',
                    method='Top two by original CV and their original cutoffs. Partition untouched-during-search validation into two grouped halves. Select on one, assess on the other, reverse; pool row predictions. Tie keeps CV winner.',
                    gate='Development support requires feedback minus blind >=0.002, positive on at least two datasets, and feedback improving over its own CV-only selection.',
                    cases=[prepare(c) for c in cases])
    if phase=='freeze':
        base.lock(DEST/'protocol.json',protocol)
        return
    base.require(protocol==base.read(DEST/'protocol.json'),'Finalist design changed')
    extras=base.read(study.screen.DEST/'protocol.json')['extras']
    prior={r['case']:r['arms'] for r in old['rows']}
    rows=[measure(c,d,extras[c['id']],prior[c['id']]) for c,d in zip(cases,protocol['cases'],strict=True)]
    gains=[r['results']['feedback']['crossfit']-r['results']['blind']['crossfit'] for r in rows]
    per_dataset={n:mean(v for v,r in zip(gains,rows,strict=True) if r['dataset']==n) for n in base.NAMES}
    per_arm={a:mean(r['results'][a]['crossfit']-r['results'][a]['cv_only'] for r in rows) for a in prior[rows[0]['case']]}
    summary=dict(difference=mean(gains),by_dataset=per_dataset,change_vs_cv=per_arm,wins=sum(d>1e-12 for d in gains),
                 ties=sum(abs(d)<=1e-12 for d in gains),losses=sum(d< -1e-12 for d in gains),
                 gate=mean(gains)>=.002 and sum(d>1e-12 for d in per_dataset.values())>=2 and per_arm['feedback']>0)
    base.lock(DEST/'results.json',dict(summary=summary,rows=rows,protocol_sha=base.sha(DEST/'protocol.json')))
    print(summary)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['freeze','score'])
    run(parser.parse_args().phase)
