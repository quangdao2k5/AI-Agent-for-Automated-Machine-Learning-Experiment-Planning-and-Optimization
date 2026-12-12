"""Rebuild confusion matrices, action evidence, budgets and paired comparisons."""
from collections import defaultdict
import json
from statistics import mean
import numpy as np

from scripts import study_weighted_feedback as study
from scripts.audit_paired_choice import compare
from scripts.grounded_suite import read,require,sha
from scripts.feedback_threshold_guard import lock
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows

OUT=study.OUT


def recount(pred,choice):
    weights=choice['weights']
    keys=choice['members']
    require(len(weights)==len(keys) and min(weights)>0 and abs(sum(weights)-1.)<1e-12,'Weights')
    confusion=[[0,0],[0,0]]
    near=0
    for index,y in enumerate(pred['labels']):
        raw=sum(w*pred['refit'][k][index] for w,k in zip(weights,keys,strict=True))/sum(weights)
        if abs(raw-choice['cutoff'])<=1e-14:
            near+=1
            raw=np.average([pred['refit'][k][index] for k in keys],weights=weights)
        confusion[y][int(raw>=choice['cutoff'])]+=1
    (tn,fp),(fn,tp)=confusion
    return tn/(2*tn+fp+fn)+tp/(2*tp+fp+fn),confusion,near


def verify_trace(target,r,labels):
    last=None
    for stage,step in zip(study.STAGES,r['trace'],strict=True):
        event=read(target/(stage+'.json'))
        require(step['plan']==event['accepted'],'Substituted response')
        request=json.loads(event['messages'][1]['content'])
        history=r['trial_ids'][:step['after']]
        require(history==request['tried'] and request['last_plan']==last and step['plan']['basis'] in history,
                'Bad history or evidence ID')
        last=step['plan']
        evidence=request['evidence']
        if target.name=='blind':
            require(evidence is None,'Feedback leaked')
            continue
        require(list(evidence['measurements'])==history,'Evidence does not match history')
        for k in history:
            pred=np.load(target.parent/'oof'/(k+'.npy'),allow_pickle=False)
            observed=study.pool.direct.observation(study.pool.choose(labels,pred))
            require(evidence['measurements'][k]==observed,'Observation not supported by saved OOF')
    require(r['selected']['anchor']==last['choice'],'Wrong anchor')


def run():
    p=study.frozen()
    results=read(OUT/'results.json')
    seal=read(OUT/'selection_lock.json')
    require(sha(OUT/'selection_lock.json')==results['selection_sha'] and seal['protocol']==sha(OUT/'protocol.json'),
            'Broken lock')
    study.verify_hashes(OUT,seal['files'])
    rows=results['rows']
    responses=set()
    details=[]
    costs=defaultdict(list)
    test_ids=defaultdict(set)
    near=0
    timeout_count=0
    for c,row in zip(p['cases'],rows,strict=True):
        name,cid=c['dataset'],c['id']
        folder=OUT/cid
        pred=read(folder/'test_predictions.json')
        _,y,_,test,_,labels,_=study.data.partitions(name,c['seed'])
        require(cid==row['case'] and name==row['dataset'] and pred['indices']==test.tolist()
                and pred['labels']==y.iloc[test].tolist() and test_ids[name].isdisjoint(test),'Test mismatch')
        test_ids[name].update(test)
        info=dict(case=cid,confusion={},charged={},cap=c['cap'])
        records={}
        for arm in study.ARMS:
            target=folder/arm
            r=records[arm]=read(target/'selection.json')
            require(len(set(r['trial_ids']))==len(r['trial_ids'])==24,'Trial count')
            require(r['trial_ids'][:8]==[a['id'] for a in c['actions'][:8]],'Warmup mismatch')
            receipts=[]
            if arm in study.LLM:
                for stage in study.STAGES:
                    event=read(target/(stage+'.json'))
                    group=read_rows(target/(stage+'.jsonl'))
                    prior=target/'timeouts'/(stage+'.json')
                    if prior.exists():
                        initial=read(prior)
                        require(event['messages']==initial['messages'] and event['schema']==initial['schema']
                                and initial['accepted'] is None,'Invalid timeout retry')
                    require(1<=len(group)<=2-int(prior.exists()) and event['accepted'] is not None
                            and event['attempts'][-1]['response_id']==group[-1]['response_id'],'Decision count')
                    receipts.extend(group)
            for rec in receipts:
                require(rec['status']=='response' and rec['session']==cid and rec['model']==study.MODEL['id']
                        and not rec['budget_anomaly'] and rec['response_id'] not in responses,'Receipt mismatch')
                responses.add(rec['response_id'])
            holds=study.holds(target)
            timeout_count+=len(holds)
            require(float(spend(receipts+holds))==r['charged']==row['arms'][arm]['charged']<=c['cap']
                    and float(spend(receipts,False))==r['usage']==row['arms'][arm]['usage'],'Budget error')
            info['charged'][arm]=r['charged']
            costs[arm].append(dict(usage=r['usage'],charged=r['charged'],held=float(spend(holds))))
            if arm in ('feedback','blind'):
                verify_trace(target,r,labels)
            for field,expected in row['arms'][arm].items():
                if field in ('usage','charged'):
                    continue
                choice=r['selected' if field=='test' else field]
                require(set(choice['members'])<=set(r['trial_ids']),'Non-trial member')
                value,matrix,boundary=recount(pred,choice)
                near+=boundary
                require(abs(value-expected)<1e-12,'Test score differs')
                if field=='test':
                    info['confusion'][arm]=matrix
        a,b=records['feedback'],records['blind']
        info.update(search_changed=set(a['trial_ids'])!=set(b['trial_ids']),
                    anchor_changed=a['selected']['anchor']!=b['selected']['anchor'],
                    chosen_cv_leader=a['selected']==a['automatic'],
                    improved_batches=sum(step['batch_best']>step['prior_best']+1e-12 for step in a['trace'][:2]))
        details.append(info)
    require(len(details)==36 and all(test_ids[n]==set(range(total)) for n,total in study.data.SOURCES.items()),
            'Coverage error')
    contrasts={arm:compare(rows,arm) for arm in study.ARMS if arm!='feedback'}
    for arm,d in results['comparisons'].items():
        require(all(contrasts[arm][k]==v for k,v in d.items() if k!='passed'),'Comparison mismatch')
    for arm,summary in results['summary'].items():
        for key,avg in summary.items():
            require(avg==mean(r['arms'][arm][key] for r in rows),'Mean score error')
    totals={a:{**{k:sum(r[k] for r in data) for k in ('usage','charged','held')},
               'peak':max(r['charged'] for r in data)} for a,data in costs.items()}
    flags={k:sum(d[k] for d in details) for k in ('search_changed','anchor_changed','chosen_cv_leader','improved_batches')}
    controls=dict(fixed_feedback_search=compare(rows,'feedback','crossed'),
                  fixed_blind_search=compare(rows,'blind','test','crossed'),
                  same_single_selector=compare(rows,'blind','single','single'),
                  same_auto_selector=compare(rows,'blind','automatic','automatic'),
                  against_auto_on_same_trials=compare(rows,'feedback','automatic'),
                  against_auto_on_studio=compare(rows,'studio','automatic'),
                  versus_weighted_rule=compare(rows,'rule','automatic'))
    lock(OUT/'audit.json',dict(results_sha=sha(OUT/'results.json'),coverage={n:len(ids) for n,ids in test_ids.items()},
         decisions=len(details)*3*3,responses=len(responses),holds=timeout_count,costs=totals,
         cases=details,threshold_boundary_checks=near,differences=flags,comparisons=contrasts,diagnostic=controls))
    print(totals,flags,len(responses),timeout_count)


if __name__=='__main__':
    run()
