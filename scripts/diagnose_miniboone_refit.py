"""Post-test sensitivity of the locked MiniBooNE winners to identical all -999 training rows."""
import numpy as np
from sklearn.metrics import f1_score
from scripts import study_nominated_finalist as study


def run():
    base=study.base
    result=base.read(study.OUT/'results.json')
    outcomes={r['case']:r['arms'] for r in result['rows']}
    cases=[]
    for c in study.frozen()['cases']:
        if c['name']!='miniboone':
            continue
        X,y,parts,_=study.bundle(c)
        marked=(X.to_numpy()==-999).all(axis=1)
        full=np.sort(np.r_[parts['search'],parts['judge']])
        test=parts['test']
        actions={a['id']:a for a in c['actions']}
        scores={}
        for arm in study.ARMS:
            old=outcomes[c['id']][arm]
            w=old['winner']
            cfg=base.decode_config(actions[w['id']]['config'],base.get_registry())
            values={}
            for label,train in [('standard',full),('without_marked_training_rows',full[~marked[full]])]:
                raw=base.studio.fit(cfg,X,y,train,test,scores=True)
                values[label]=float(f1_score(y.iloc[test],raw>=w['cutoff'],average='macro'))
            base.require(values['standard']==old['test'],'Original score mismatch')
            scores[arm]=dict(**values,id=w['id'],cutoff=w['cutoff'])
        cases.append(dict(case=c['id'],marked={k:int(marked[v].sum()) for k,v in parts.items()},
                          column0_sd_search=float(X.iloc[parts['search'],0].std()),
                          column0_sd_refit=float(X.iloc[full,0].std()),scores=scores))
    base.lock(study.OUT/'refit_diagnosis.json',dict(scope='Post-test sensitivity only; identical test rows, winners, cutoffs and seeds. Only all -999 training rows omitted in the alternate fit.',results_sha=base.sha(study.OUT/'results.json'),cases=cases))
    print(cases)


if __name__=='__main__':
    run()
