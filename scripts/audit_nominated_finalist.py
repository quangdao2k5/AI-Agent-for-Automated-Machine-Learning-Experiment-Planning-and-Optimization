"""Independently reproduce trial counts, nomination timing and paired scores from receipts."""
import json

import numpy as np
from sklearn.metrics import confusion_matrix, f1_score
from statistics import mean

from scripts import study_nominated_finalist as study

base=study.base
OUT=study.OUT


def run():
    protocol=study.frozen()
    result=base.read(OUT/'results.json')
    seal=base.read(OUT/'selection_lock.json')
    base.require(result['selection_sha']==base.sha(OUT/'selection_lock.json') and seal['protocol']==base.sha(OUT/'protocol.json'),'Lock mismatch')
    base.verify_hashes(OUT,seal['files'])
    results={r['case']:r for r in result['rows']}
    joined={}
    audit=[]
    for c in protocol['cases']:
        cid=c['id']
        dataset=c['name']
        arm_results=results[cid]['arms']
        j=base.read(OUT/cid/'judge_predictions.json')
        t=base.read(OUT/cid/'test_predictions.json')
        X,y,parts,folds=study.bundle(c)
        base.require(j['rows']==parts['judge'].tolist() and t['indices']==parts['test'].tolist()
                     and t['labels']==y.iloc[parts['test']].tolist() and j['y']==y.iloc[parts['judge']].tolist(),'Row identity mismatch')
        by_arm={}
        lr=float(f1_score(t['labels'],np.array(t['probabilities']['initial_lr'])>=.50,average='macro'))
        base.require(lr==results[cid]['lr'],'Initial LR mismatch')
        for arm in study.ARMS:
            rec=base.read(OUT/cid/arm/'selection.json')
            actions=list(rec['trials'][:8])
            base.require(actions==[a['id'] for a in c['actions'][:8]],'Warmup mismatch')
            for turn,decision in zip(study.TURNS,rec['trace'],strict=True):
                raw=base.read(OUT/cid/arm/f'after_{turn:02}'/f'{study.STAGE}.json')
                context=json.loads(raw['messages'][1]['content'])
                base.require(actions==context['tried'] and
                             (context['cv'] is None if arm=='blind' else list(context['cv'])==actions),'Hidden or temporal evidence mismatch')
                plan=decision['plan']
                base.require(decision['valid']==(raw['accepted'] is not None) and
                             (not decision['valid'] or plan==raw['accepted']),'Decision mismatch')
                base.require(plan['probe'] in plan['batch'] and not set(actions).intersection(plan['batch']),'Nominee already observed')
                actions+=plan['batch']
            base.require(len(set(actions))==24 and actions==rec['trials'],'Trial replay mismatch')
            points={a:base.read(OUT/cid/'cv'/f'{a}.json') for a in actions}
            leader=max(actions,key=lambda a:points[a]['values']['macro_f1'])
            nominated=rec['trace'][-1]['plan']
            options=list(dict.fromkeys([(leader,points[leader]['cutoff']),
                     (nominated['probe'],points[nominated['probe']]['cutoff']),(nominated['probe'],nominated['cutoff'])]))
            values=[f1_score(j['y'],np.array(j['scores'][a])>=cutoff,average='macro') for a,cutoff in options]
            best=options[int(np.argmax(values))]
            base.require([(q['id'],q['cutoff']) for q in rec['choices']]==options and
                         np.allclose(values,[q['judge'] for q in rec['choices']],atol=1e-12,rtol=0) and
                         best==(rec['winner']['id'],rec['winner']['cutoff']),'Judge replay differs')
            pred=np.array(t['probabilities'][best[0]])>=best[1]
            score=f1_score(t['labels'],pred,average='macro')
            cvonly=f1_score(t['labels'],np.array(t['probabilities'][leader])>=points[leader]['cutoff'],average='macro')
            base.require(score==arm_results[arm]['test'] and cvonly==arm_results[arm]['cv_only'],'Test score mismatch')
            table=joined.setdefault((dataset,arm),{})
            for idx,label,v in zip(t['indices'],t['labels'],pred,strict=True):
                base.require(idx not in table,'Test row was scored twice')
                table[idx]=(label,int(v))
            by_arm[arm]=dict(leader=leader,nominee=nominated['probe'],selected=best[0],cutoff=best[1],
                             changed_vs_cv=best!=options[0],test=score,cv_only=cvonly,charged=rec['charged'])
        audit.append(dict(case=cid,dataset=dataset,arms=by_arm,lr=lr,
                          difference=by_arm['feedback']['test']-by_arm['blind']['test']))
    pooled={}
    for (name,arm),pairs in joined.items():
        n=len(study.data.dataset(name)[0])
        base.require(sorted(pairs)==list(range(n)),'Pooled test rows missing')
        truth,pred=zip(*(pairs[i] for i in range(n)),strict=True)
        pooled.setdefault(name,{})[arm]=dict(n=n,confusion=confusion_matrix(truth,pred,labels=[0,1]).tolist(),
                                              macro_f1=f1_score(truth,pred,average='macro'))
    flips={}
    for name in study.data.SOURCES:
        blind=joined[name,'blind']
        feedback=joined[name,'feedback']
        flips[name]={}
        for label in (0,1):
            ids=[i for i,(truth,_) in blind.items() if truth==label]
            flips[name][str(label)]=dict(n=len(ids),
                recovered=sum(blind[i][1]!=label and feedback[i][1]==label for i in ids),
                lost=sum(blind[i][1]==label and feedback[i][1]!=label for i in ids))
    base.require(abs(mean(r['difference'] for r in audit)-result['summary']['mean_delta'])<1e-12,'Paired mean differs')
    base.lock(OUT/'audit.json',dict(cases=audit,pooled=pooled,paired_changes=flips,verified_test_rows=sum(len(x) for x in joined.values()),
                                   results_sha=base.sha(OUT/'results.json')))
    print('Verified',len(audit),'pairs;',sum(len(x) for x in joined.values()),'row predictions across both arms')


if __name__=='__main__':
    run()
