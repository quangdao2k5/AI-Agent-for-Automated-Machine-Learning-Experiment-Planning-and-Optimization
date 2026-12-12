"""Recompute test scores from locked predictions and audit the feedback boundary."""
from collections import defaultdict
import json
from statistics import mean

import numpy as np

from scripts import study_feedback_portfolio as study
from scripts.grounded_suite import read, require, sha
from scripts.feedback_threshold_guard import lock
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows

OUT = study.OUT


def recount(scores, labels, choice):
    matrix = [[0,0],[0,0]]
    for row, label in enumerate(labels):
        total = sum(scores[k][row] for k in choice['members'])
        matrix[label][int(total/len(choice['members']) >= choice['cutoff'])] += 1
    (tn,fp),(fn,tp) = matrix
    return tn/(2*tn+fp+fn) + tp/(2*tp+fp+fn), matrix


def check_plan(case, arm, record, labels):
    folder = OUT/case['id']
    tried = record['trial_ids'][:8]
    trace = record['trace']
    require(tried==[a['id'] for a in case['actions'][:8]], 'Different warmups')
    previous = None
    for i,stage in enumerate(study.STAGES):
        event = read(folder/arm/(stage+'.json'))
        inputs = json.loads(event['messages'][1]['content'])
        require(inputs['tried']==tried and inputs['previous_plan']==previous,'Incorrect history')
        require(record['trace'][i]['plan']==event['accepted'],'Plan changed')
        if arm=='blind':
            require(inputs['measurements'] is None,'Blind arm received feedback')
        else:
            require(list(inputs['measurements'])==tried,'Evidence does not match tried IDs')
            for key in tried:
                predictions = np.load(folder/'oof'/(key+'.npy'),allow_pickle=False)
                point = study.policy.choose(labels,predictions)
                require(study.policy.direct.observation(point)==inputs['measurements'][key],'Measurement mismatch')
        previous = event['accepted']
        require(previous['basis'] in tried, 'Unknown evidence')
        if i<2:
            require(len(trace[i]['batch'])==8,'Wrong batch size')
            tried = tried + trace[i]['batch']
    require(len(set(tried))==24 and tried==record['trial_ids'],'Schedule changed')


def run():
    p = study.frozen()
    seal = read(OUT/'selection_lock.json')
    results = read(OUT/'results.json')
    require(sha(OUT/'protocol.json')==seal['protocol'] and sha(OUT/'selection_lock.json')==results['selection_sha'],
            'Lock mismatch')
    study.verify_hashes(OUT,seal['files'])
    cases = {r['case']:r for r in results['rows']}
    coverage = defaultdict(set)
    costs = defaultdict(list)
    response_ids = set()
    reports = []
    for case in p['cases']:
        cid = case['id']
        name = case['dataset']
        folder = OUT/cid
        pred = read(folder/'test_predictions.json')
        _,y,_,test,_,train_labels,_ = study.data.partitions(name,case['seed'])
        require(test.tolist()==pred['indices'] and y.iloc[test].tolist()==pred['labels'],'Test split mismatch')
        require(coverage[name].isdisjoint(test),'Duplicate test row')
        coverage[name].update(test)
        report = dict(case=cid,confusion={},predictions_sha=sha(folder/'test_predictions.json'))
        records = {}
        for arm in study.ARMS:
            r = records[arm] = read(folder/arm/'selection.json')
            receipts = [rec for stage in study.STAGES for rec in read_rows(folder/arm/(stage+'.jsonl'))]
            require(len(receipts)==3 and len(set(r['trial_ids']))==24,'Trial or request count differs')
            receipts.extend(study.extra_receipts(folder/arm))
            for rec in receipts:
                require(rec['status']=='response' and rec['model']==p['model']['id']
                        and rec['response_id'] not in response_ids and not rec['budget_anomaly'],'Receipt mismatch')
                response_ids.add(rec['response_id'])
            hold = p['initial_hold'] if arm=='studio' and cid=='votes_42' else 0.
            require(float(spend(receipts))+hold==r['charged']<=case['cap']
                    and float(spend(receipts,False))==r['usage'],'Budget mismatch')
            costs[arm].append(r)
            if arm!='studio':
                check_plan(case,arm,r,train_labels)
            for key in ('selected','single','top_five'):
                require(set(r[key]['members'])<=set(r['trial_ids']),'Untried ensemble member')
                score,matrix = recount(pred['scores'],pred['labels'],r[key])
                target = cases[cid]['arms'][arm]['test' if key=='selected' else key]
                require(abs(score-target)<1e-12,'Test metric differs')
                if key=='selected':
                    report['confusion'][arm] = matrix
        a,b = records['feedback'],records['blind']
        report.update(different_search=set(a['trial_ids'])!=set(b['trial_ids']),
                      different_final_vote=a['trace'][-1]['plan']['choice']!=b['trace'][-1]['plan']['choice'],
                      different_models=set(a['selected']['members'])!=set(b['selected']['members']))
        reports.append(report)
    require(len(cases)==len(reports)==18 and len(response_ids)==163,'Incomplete study')
    for name,ids in coverage.items():
        require(ids==set(range(study.data.SOURCES[name][2])),'Omitted rows')
    costs_by_arm = {a:dict(usage=sum(r['usage'] for r in recs),charged=sum(r['charged'] for r in recs),
                           peak=max(r['charged'] for r in recs)) for a,recs in costs.items()}
    differences = {key:sum(r[key] for r in reports) for key in ('different_search','different_final_vote','different_models')}
    sensitivity = {}
    original_ids = read(study.FIRST/'status.json')['complete']
    intact = [cases[k] for k in original_ids]
    require(len(intact)==17 and 'glass_137' not in original_ids, 'Wrong first-pass subset')
    complete_only = {}
    for arm in ('blind','studio'):
        complete_only[arm] = study.comparison(intact,arm)
        require(study.comparison(list(cases.values()),arm)==results['comparisons'][arm], 'Different comparison')
        deltas = results['comparisons'][arm]['by_dataset']
        sensitivity[arm] = {n:mean(d for k,d in deltas.items() if k!=n) for n in deltas}
    lock(OUT/'audit.json',dict(results_sha=sha(OUT/'results.json'),cases=reports,costs=costs_by_arm,
         differences=differences,leave_one_dataset_out=sensitivity,unique_responses=len(response_ids),
         without_recovered_case=complete_only,accepted_decisions=162,
         test_rows_by_dataset={name:len(ids) for name,ids in coverage.items()}))
    print(costs_by_arm,differences,sensitivity)


if __name__=='__main__':
    run()
