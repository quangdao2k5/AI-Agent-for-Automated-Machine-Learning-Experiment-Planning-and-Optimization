"""Independent score, trace, cost and sensitivity checks for the paired-choice study."""
from collections import defaultdict
import json
from statistics import mean
import numpy as np

from scripts import resume_paired_choice as recovery
from scripts.grounded_suite import read,require,sha
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows
from scripts.feedback_threshold_guard import lock

study=recovery.study
OUT=study.OUT


def calculate(pred,selected,combine):
    members=selected['members']
    matrix=[[0,0],[0,0]]
    for i,y in enumerate(pred['labels']):
        value=mean(pred['refit'][k][i] for k in members)
        if combine:
            value=.5*(value+mean(pred['fold_mean'][k][i] for k in members))
        matrix[y][int(value>=selected['cutoff'])]+=1
    (tn,fp),(fn,tp)=matrix
    return tn/(2*tn+fp+fn)+tp/(2*tp+fp+fn),matrix


def check_trace(folder,arm,r,labels):
    previous=None
    for step,stage in zip(r['trace'],study.STAGES,strict=True):
        event=read(folder/arm/(stage+'.json'))
        payload=json.loads(event['messages'][1]['content'])
        trial_ids=r['trial_ids'][:step['after']]
        require(payload['tried']==trial_ids and payload['last_plan']==previous
                and event['accepted']==step['plan'] and step['plan']['basis'] in trial_ids,'Invalid trajectory')
        previous=event['accepted']
        obs=payload['evidence']
        if arm=='blind':
            require(obs is None,'Leaked measurement')
            continue
        require(list(obs['measurements'])==trial_ids,'Missing observations')
        for k in trial_ids:
            p=study.pool.choose(labels,np.load(folder/'oof'/(k+'.npy'),allow_pickle=False))
            require(study.pool.direct.observation(p)==obs['measurements'][k],'Wrong point')
        if step['after']==24:
            require(len(obs['alternatives'])==len(r['alternatives'])==36,'Invalid options')
            for code,alt in r['alternatives'].items():
                item=obs['alternatives'][code]
                require(item['members']==alt['members'] and set(alt['members'])<=set(trial_ids)
                        and item['cv']==round(alt['values']['macro_f1'],6),'False ensemble statistic')


def sign_flip(values):
    """Count two-sided sign flips by combining two sorted half sets, including ties."""
    def sums(xs):
        result=np.zeros(1)
        for x in xs:
            result=np.concatenate([result+x,result-x])
        return result
    n=len(values)
    threshold=(abs(mean(values))-1e-12)*n
    if threshold<=0:
        return 1.
    a=sums(values[:n//2])
    b=np.sort(sums(values[n//2:]))
    lo=np.searchsorted(b,-threshold-a,side='right')
    hi=np.searchsorted(b,threshold-a,side='left')
    return int(np.sum(lo+len(b)-hi))/2**n


def compare(rows,other,key='test',own='test'):
    by_set=defaultdict(list)
    delta=[]
    for r in rows:
        d=r['arms']['feedback'][own]-r['arms'][other][key]
        by_set[r['dataset']].append(d)
        delta.append(d)
    avg={k:mean(x) for k,x in by_set.items()}
    effect=mean(avg.values())
    wins=sum(d>1e-12 for d in delta)
    losses=sum(d< -1e-12 for d in delta)
    omitted={k:mean(d for j,d in avg.items() if j!=k) for k in avg}
    return dict(delta=effect,by_dataset=avg,positive=sum(v>1e-12 for v in avg.values()),wins=wins,
                ties=len(delta)-wins-losses,losses=losses,omit_one=omitted,sign_flip_two_sided=sign_flip(list(avg.values())))


def run():
    p=recovery.verify()
    seal=read(OUT/'selection_lock.json')
    results=read(OUT/'results.json')
    require(sha(OUT/'protocol.json')==seal['protocol'] and sha(OUT/'selection_lock.json')==results['selection_sha'],
            'Lock mismatch')
    study.verify_hashes(OUT,seal['files'])
    coverage=defaultdict(set)
    costs=defaultdict(list)
    seen=set()
    details=[]
    rows=results['rows']
    require(len(rows)==len(p['cases'])==24,'Incomplete data')
    for c,row in zip(p['cases'],rows,strict=True):
        cid=c['id']
        name=c['dataset']
        folder=OUT/cid
        pred=read(folder/'test_predictions.json')
        _,y,_,test,_,labels,_=study.data.partitions(name,c['seed'])
        require(row['case']==cid and row['dataset']==name and test.tolist()==pred['indices']
                and y.iloc[test].tolist()==pred['labels'] and coverage[name].isdisjoint(test),'Test mismatch')
        coverage[name].update(test)
        records={}
        info=dict(case=cid,confusion={},charged={},cap=c['cap'])
        for arm in study.ARMS:
            target=folder/arm
            r=records[arm]=read(target/'selection.json')
            require(len(set(r['trial_ids']))==len(r['trial_ids'])==24,'Invalid ML budget')
            holds=recovery.receipts(target)
            receipts=[]
            for stage in study.STAGES:
                evt=read(target/(stage+'.json'))
                chunk=read_rows(target/(stage+'.jsonl'))
                saved=target/'timeout'/(stage+'.json')
                if saved.exists():
                    failure=read(saved)
                    require(evt['messages']==failure['messages'] and evt['schema']==failure['schema'],'Different retry')
                require(1<=len(chunk)<=2-int(saved.exists()) and evt['accepted'] is not None,'Invalid retry')
                receipts.extend(chunk)
            for rec in receipts:
                require(rec['status']=='response' and rec['model']==p['model']['id'] and rec['session']==cid
                        and rec['response_id'] not in seen and not rec['budget_anomaly'],'Receipt mismatch')
                seen.add(rec['response_id'])
            charge=float(spend(receipts+holds))
            require(float(spend(receipts,False))==r['usage']==row['arms'][arm]['usage']
                    and float(spend(receipts))==r['charged']==row['arms'][arm]['charged']
                    and charge<=c['cap'],'Invalid budget')
            costs[arm].append(dict(usage=r['usage'],charged=charge,held=float(spend(holds))))
            info['charged'][arm]=charge
            keys={'test':('selected',arm!='studio')}
            if arm!='studio':
                check_trace(folder,arm,r,labels)
                keys.update(refit=('selected',False),single_refit=('single',False),
                            auto=('auto',True),single=('single',True),crossed=('crossed',True))
            for key,(src,combine) in keys.items():
                require(set(r[src]['members'])<=set(r['trial_ids']),'Unmeasured predictor')
                value,matrix=calculate(pred,r[src],combine)
                require(abs(value-row['arms'][arm][key])<1e-12,'Wrong score')
                if key=='test':
                    info['confusion'][arm]=matrix
        a,b=records['feedback'],records['blind']
        info.update(search_changed=set(a['trial_ids'])!=set(b['trial_ids']),
                    code_changed=a['trace'][-1]['plan']['choice']!=b['trace'][-1]['plan']['choice'],
                    changed_members=set(a['selected']['members'])!=set(b['selected']['members']),
                    used_pair=len(a['selected']['members'])==2,
                    top_single=a['selected']==a['single'])
        details.append(info)
    for n,ids in coverage.items():
        require(ids==set(range(study.data.SOURCES[n][2])),'Incomplete coverage')
    totals={a:{**{k:sum(r[k] for r in data) for k in ('usage','held','charged')},
               'peak':max(r['charged'] for r in data)} for a,data in costs.items()}
    flags={k:sum(d[k] for d in details) for k in ('search_changed','code_changed','changed_members','used_pair','top_single')}
    contrasts={a:compare(rows,a) for a in ('studio','blind')}
    for a,d in contrasts.items():
        require(all(d[k]==v for k,v in results['comparisons'][a].items() if k!='passed'),'Mismatched comparison')
    for a in study.ARMS:
        for k,avg in results['summary'][a].items():
            require(avg==mean(r['arms'][a][k] for r in rows),'Mismatched mean')
    intact=[r for r in rows if r['case'] not in recovery.TIMEOUTS]
    report=dict(results_sha=sha(OUT/'results.json'),coverage={n:len(v) for n,v in coverage.items()},
        costs=totals,unique_responses=len(seen),holds=len(recovery.TIMEOUTS),differences=flags,cases=details,
        comparisons=contrasts,without_timeouts={a:compare(intact,a) for a in ('studio','blind')},
        diagnostic=dict(same_feedback_schedule=compare(rows,'feedback','crossed'),
                        same_blind_schedule=compare(rows,'blind','test','crossed'),
                        automatic_single=compare(rows,'blind','single','single'),
                        automatic_pair=compare(rows,'blind','auto','auto'),without_bagging=compare(rows,'blind','refit','refit')))
    lock(OUT/'audit.json',report)
    print(totals,len(seen),flags)


if __name__=='__main__':
    run()
