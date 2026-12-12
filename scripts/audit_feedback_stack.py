"""Check raw OOF features, fitted logistic weights, test outcomes and API receipts."""
import json
from collections import defaultdict
from math import sqrt
from statistics import mean

import numpy as np
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits

from scripts import study_feedback_stack as study
from scripts.audit_paired_choice import compare
from scripts.grounded_suite import read,require,sha
from scripts.feedback_threshold_guard import lock
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows

OUT=study.OUT


def check_outputs(pred,choice,folder,labels):
    ids=choice['members']
    if 'coef' in choice:
        X=np.column_stack([np.load(folder/'oof'/(k+'.npy'),allow_pickle=False).mean(axis=0) for k in ids])
        estimator=LogisticRegression(C=10,max_iter=2000).fit(X,labels)
        require(np.allclose(estimator.coef_[0],choice['coef'],rtol=0,atol=1e-10)
                and abs(estimator.intercept_[0]-choice['intercept'])<1e-10,'Different meta-model')
        values=estimator.predict_proba(np.column_stack([pred['refit'][k] for k in ids]))[:,1]
        threshold=sqrt(sum(labels))/(sqrt(sum(labels))+sqrt(len(labels)-sum(labels)))
        require(abs(threshold-choice['cutoff'])<1e-12,'Wrong prevalence')
    else:
        require(len(ids)==1,'Single model required')
        values=pred['refit'][ids[0]]
    matrix=[[0,0],[0,0]]
    for value,y in zip(values,pred['labels'],strict=True):
        matrix[y][int(value>=choice['cutoff'])]+=1
    (tn,fp),(fn,tp)=matrix
    return tn/(2*tn+fp+fn)+tp/(2*tp+fp+fn),matrix


def verify_history(folder,arm,record,labels):
    prior=None
    ids=record['trial_ids']
    for stage,step in zip(study.STAGES[:2],record['trace'],strict=True):
        event=read(folder/arm/(stage+'.json'))
        raw=json.loads(event['messages'][1]['content'])
        history=ids[:step['after']]
        require(event['accepted']==step['plan'] and raw['tried']==history and raw['last_plan']==prior
                and step['plan']['basis'] in history,'Wrong history')
        prior=step['plan']
        require(step['families']==[raw['families'][code] for code in prior['choice']],'Wrong families')
        require(ids[len(history):len(history)+8]==step['batch'],'Changed batch')
        if arm=='blind':
            require(raw['evidence'] is None,'Leaked results')
        else:
            observations=raw['evidence']['measurements']
            require(list(observations)==history,'Missing observations')
            for k in history:
                pred=np.load(folder/'oof'/(k+'.npy'),allow_pickle=False)
                p=study.pool.choose(labels,pred)
                require(study.pool.direct.observation(p)==observations[k],'Invalid CV evidence')


def verify_cost(arm,target,c,record,seen):
    receipts=[]
    stages=study.STAGES[:{'feedback':2,'blind':2,'studio':3}.get(arm,0)]
    for stage in stages:
        evt=read(target/(stage+'.json'))
        group=read_rows(target/(stage+'.jsonl'))
        prior=target/'timeouts'/(stage+'.json')
        if prior.exists():
            e=read(prior)
            require(e['messages']==evt['messages'] and e['schema']==evt['schema']
                    and e['accepted'] is None and read(target/'timeouts'/(stage+'_error.json'))['type']=='APITimeoutError',
                    'Non-timeout retry')
        require(1<=len(group)<=2-int(prior.exists()) and evt['attempts'][-1]['response_id']==group[-1]['response_id']
                and evt['accepted'] is not None,'Request count mismatch')
        receipts.extend(group)
    for rec in receipts:
        require(rec['status']=='response' and rec['session']==c['id'] and rec['model']==study.MODEL['id']
                and not rec['budget_anomaly'] and rec['response_id'] not in seen,'Receipt mismatch')
        seen.add(rec['response_id'])
    holds=study.holds(target)
    usage,charged=float(spend(receipts,False)),float(spend(receipts+holds))
    require(charged==record['charged']<=c['cap'] and usage==record['usage'],'Cap or usage mismatch')
    return dict(usage=usage,charged=charged,held=float(spend(holds)),timeouts=len(holds))


@threadpool_limits.wrap(limits=1)
def run():
    p=study.frozen()
    results=read(OUT/'results.json')
    seal=read(OUT/'selection_lock.json')
    require(sha(OUT/'selection_lock.json')==results['selection_sha'] and seal['protocol']==sha(OUT/'protocol.json'),
            'Broken lock')
    study.verify_hashes(OUT,seal['files'])
    rows=results['rows']
    seen=set()
    details=[]
    costs=defaultdict(list)
    test_ids=defaultdict(set)
    for c,row in zip(p['cases'],rows,strict=True):
        name,cid=c['dataset'],c['id']
        folder=OUT/cid
        pred=read(folder/'test_predictions.json')
        _,y,_,test,_,labels,_=study.data.partitions(name,c['seed'])
        require(cid==row['case'] and name==row['dataset'] and pred['indices']==test.tolist()
                and pred['labels']==y.iloc[test].tolist() and test_ids[name].isdisjoint(test),'Test mismatch')
        test_ids[name].update(test)
        info=dict(case=cid,confusion={},charged={},cap=c['cap'])
        records={a:read(folder/a/'selection.json') for a in study.ARMS}
        families={a['id']:a['family'] for a in c['actions']}
        for arm,r in records.items():
            ids=r['trial_ids']
            require(len(set(ids))==len(ids)==24 and ids[:8]==list(families)[:8],'Incorrect trial count')
            expense=verify_cost(arm,folder/arm,c,r,seen)
            costs[arm].append(expense)
            info['charged'][arm]=r['charged']
            if arm in ('feedback','blind'):
                verify_history(folder,arm,r,labels)
                other=records['blind' if arm=='feedback' else 'feedback']
                for key,source in [('selected',r),('crossed',other)]:
                    require(r[key]['members']==[k for k in ids if families[k] in source['trace'][1]['families']],
                            'Incorrect shortlist')
            for field,expected in row['arms'][arm].items():
                if field in ('usage','charged'):
                    require(expected==expense[field],'Cost drift')
                    continue
                choice=r['selected' if field=='test' else field]
                require(set(choice['members'])<=set(ids),'Non-trial member')
                value,matrix=check_outputs(pred,choice,folder,labels)
                require(abs(value-expected)<1e-12,'Test score differs')
                if field=='test':
                    info['confusion'][arm]=matrix
        a,b=records['feedback'],records['blind']
        info.update(search_changed=set(a['trial_ids'])!=set(b['trial_ids']),
                    shortlist_changed=a['trace'][1]['families']!=b['trace'][1]['families'],
                    feedback_revised=a['trace'][0]['families']!=a['trace'][1]['families'],
                    blind_revised=b['trace'][0]['families']!=b['trace'][1]['families'],
                    improved_batches=sum(s['batch_best']>s['prior_best']+1e-12 for s in a['trace']))
        details.append(info)
    require(len(details)==36 and all(test_ids[n]==set(range(total)) for n,total in study.data.SOURCES.items()),
            'Coverage error')
    contrasts={arm:compare(rows,arm) for arm in study.ARMS if arm!='feedback'}
    for arm,d in results['comparisons'].items():
        require(all(contrasts[arm][k]==v for k,v in d.items() if k!='passed'),'Contrast mismatch')
    for arm,summary in results['summary'].items():
        for key,avg in summary.items():
            require(avg==mean(r['arms'][arm][key] for r in rows),'Mean score error')
    totals={a:{**{k:sum(r[k] for r in data) for k in ('usage','charged','held','timeouts')},
               'peak':max(r['charged'] for r in data)} for a,data in costs.items()}
    flags={k:sum(d[k] for d in details) for k in ('search_changed','shortlist_changed','feedback_revised',
                                                'blind_revised','improved_batches')}
    controls=dict(fixed_feedback_search=compare(rows,'feedback','crossed'),
                  fixed_blind_search=compare(rows,'blind','test','crossed'),
                  same_single_selector=compare(rows,'blind','single','single'),
                  same_auto_selector=compare(rows,'blind','automatic','automatic'),
                  against_auto_on_same_trials=compare(rows,'feedback','automatic'),
                  against_auto_on_studio=compare(rows,'studio','automatic'),
                  versus_stacked_rule=compare(rows,'rule','automatic'))
    subsets={name:{a:compare([r for r in rows if (r['dataset'] in study.data.POSITIVE)==public],a)
                   for a in ('blind','studio')} for name,public in [('pmlb',True),('generated',False)]}
    lock(OUT/'audit.json',dict(results_sha=sha(OUT/'results.json'),coverage={n:len(v) for n,v in test_ids.items()},
        costs=totals,responses=len(seen),cases=details,differences=flags,comparisons=contrasts,
        subgroups=subsets,diagnostic=controls))
    print(totals,flags,len(seen))


if __name__=='__main__':
    run()
