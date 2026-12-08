"""Replay decisions and evaluate the frozen allocation comparison on test."""
import json
from statistics import mean

import numpy as np

from scripts import feedback_allocation_study as study
from scripts.attainable_target_gate import verified_score
from scripts.feedback_allocation import choose
from scripts.grounded_runtime.budget import amount, spend
from scripts.grounded_suite import read, require, sha
from scripts.matched_v1.decision import validate_shape
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.guard import quote
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import create_splits
from src.final_evaluation import _fit_test
from src.llm.integrity import decode_config
from src.registry import get_registry
from src.storage import write_json_atomic

BASE=study.BASE
TOLERANCE=1e-12


def checkpoint(case, c, past, event, tried, selected, decision, arm):
    remaining=[a for a in case['catalogue'] if a['id'] not in tried]
    menu=[next(a for a in remaining if a['family']==m)
          for m in dict.fromkeys(a['family'] for a in remaining)]
    visible={i:(mean(s) if s is not None else None) for i,s in tried.items()} if arm=='feedback' else None
    previous=next(({'at':r['turn'],'experiment_id':r['selected_id'],'plan':r['plan'],
                    'cv':mean(r['scores']) if arm=='feedback' and r['scores'] is not None else None,
                    'incumbent_before':r['incumbent_before'] if arm=='feedback' else None}
                   for r in reversed(past) if 'plan' in r),None)
    messages,schema=study.request(case,menu,selected,decision,previous,visible,list(tried))
    require(event['messages']==messages and event['schema']==schema,'Checkpoint request differs')
    if 'plan' in event:
        validate_shape(event['plan'],schema)
        require(json.loads(event['raw_response'])==event['plan'],'Plan differs from response')
        require(event['plan']['action_id']==event['selected_id'],'Plan/action mismatch')
    else:
        require('fallback' in event and event['selected_id']==selected['id'],'Unexplained fallback')
    return quote(messages,schema,{'model':c['model'],'max_output_tokens':c['output_tokens']},c['profile'])


def verify_session(case,c,arm,folds):
    folder=BASE/'sessions'/case['id']/arm
    complete=read(folder/'complete.json')
    require(complete=={'state_sha256':sha(folder/'state.json'),'ledger_sha256':sha(folder/'ledger.jsonl'),
                       'contract_sha256':sha(BASE/'study_contract.json')},'Session receipt differs')
    events=read(folder/'state.json')['events']
    ledger=read_rows(folder/'ledger.jsonl')
    require(len(events)==c['trials'] and len(ledger)<=len(c['checkpoints']),'Session incomplete')
    tried={};cursor=0;changed=[];plans=[];receipts={}
    candidates={a['id']:a for a in case['catalogue']}
    for turn,event in enumerate(events,1):
        require(event['status']=='executed' and event['turn']==turn,'Invalid event')
        selected,decision=choose(case['catalogue'],tried,tried if arm=='feedback' else None)
        blind=choose(case['catalogue'],tried)[0]
        require(event['allocator_id']==selected['id'] and event['allocation']==decision and
                event['counterfactual_without_scores_id']==blind['id'],'Decision replay differs')
        if turn in c['checkpoints']:
            request=checkpoint(case,c,events[:turn-1],event,tried,selected,decision,arm)
            if event.get('fallback')!='ProposerBudgetExhausted' and cursor<len(ledger):
                entry=ledger[cursor]
                require(entry['request_quote']==request and entry['reserved_usd']==request['reserved_usd'],'Quote differs')
                require(spend(ledger[:cursor])+amount(entry['reserved_usd'])<=amount(case['cap_usd']),'Admission exceeds cap')
                cursor+=1
                if entry['status']=='response':
                    require(not entry.get('budget_anomaly') and entry['model']==c['model']['id'],'Response anomaly')
                    require(entry['prompt_tokens']<=request['input_tokens_reserved'] and entry['completion_tokens']<=c['output_tokens'],
                            'Token envelope exceeded')
                    if 'response_id' in event:
                        require(event['response_id']==entry['response_id'],'Response mismatch')
                else:
                    require(entry['status']=='unknown' and 'fallback' in event,'Unexpected unmeasured request')
            plans.append({'turn':turn,'selected_id':event['selected_id'],'plan':event.get('plan'),
                          'fallback':event.get('fallback')})
        else:
            require(event['selected_id']==selected['id'],'Non-checkpoint action differs')
            if selected['id']!=blind['id']:
                changed.append(turn)
        cid=event['selected_id']
        require(cid in candidates and cid not in tried,'Invalid or repeated candidate')
        scores=[]
        for tag,ff in folds.items():
            p=BASE/'cache'/case['id']/cid/f'{tag}.json'
            raw=read(p)
            require(raw['config']==candidates[cid]['config'],'Cached configuration changed')
            receipts[str(p.relative_to(study.ROOT))]=sha(p)
            if raw['status']=='success':
                verified_score(raw)
                require([int(np.asarray(cm).sum()) for cm in raw['confusion_matrices']]==
                        [len(va) for _,va in ff],'CV block size differs')
                scores.extend(raw['cv_scores']['macro_f1'])
        scores=scores if len(scores)==9 else None
        require(scores==event['scores'],'Recomputed feedback differs')
        tried[cid]=scores
    require(cursor==len(ledger) and spend(ledger)<=amount(case['cap_usd']),'Unbound requests or overspend')
    best=max((cid for cid in tried if tried[cid] is not None),key=lambda cid:mean(tried[cid]))
    return {'case':case['id'],'arm':arm,'selected':candidates[best]['config'],'cv_macro_f1':mean(tried[best]),
            'ordered_configs':list(tried),'valid_plans':sum(p['plan'] is not None for p in plans),'plans':plans,
            'response_ids':[r['response_id'] for r in ledger if r['status']=='response'],
            'unknown':sum(r['status']=='unknown' for r in ledger),'budget_usd':float(spend(ledger)),
            'usage_usd':float(spend([r for r in ledger if r['status']=='response'],False)),
            'feedback_changed_allocation_turns':changed,'state_sha256':complete['state_sha256'],
            'cv_file_sha256':receipts,'failed_ml':sum(s is None for s in tried.values())}


def main():
    c=study.contract()
    verified=[]
    for case in c['cases']:
        _,_,folds,split,ids=study.bundle(case['dataset'],case['seed'])
        require(split_fingerprint(split)==case['split_sha256'] and split_fingerprint(folds)==case['folds_sha256'],
                'Data split changed')
        shared=[verify_session(case,c,arm,folds) for arm in c['arms']]
        require(shared[0]['ordered_configs'][:8]==shared[1]['ordered_configs'][:8],'Warm-up differs')
        verified.extend(shared)
    ids=[i for r in verified for i in r['response_ids']]
    require(len(ids)==len(set(ids)),'Duplicate response ID')
    lock=BASE/'test_selection_lock.json'
    record={'contract_sha256':sha(BASE/'study_contract.json'),'sessions':verified}
    if lock.exists():
        require(read(lock)==record,'Locked selections differ')
    else:
        write_json_atomic(lock,record)
    scores=[]
    for case in c['cases']:
        X,y,groups,_=study.load_data(case['dataset'])
        split=create_splits(X,y,groups,case['seed'])
        require(split_fingerprint(split)==case['split_sha256'],'Test split changed')
        fold_scores={}
        for arm in c['arms']:
            row=next(r for r in verified if r['case']==case['id'] and r['arm']==arm)
            config=decode_config(row['selected'],get_registry())
            folder=BASE/'sessions'/case['id']/arm
            output=folder/'test.json'
            model_path=folder/'final.joblib'
            if not output.exists():
                test=_fit_test(config,X,y,split,{'numeric_columns':list(X.columns),'categorical_columns':[]},model_path)
                write_json_atomic(output,{**test,'selection_sha256':sha(lock),'model_sha256':sha(model_path)})
            test=read(output)
            require(test['selection_sha256']==sha(lock) and test['model_sha256']==sha(model_path),'Test receipt changed')
            fold_scores[arm]=test['test_macro_f1']
        scores.append({'case':case['id'],'dataset':case['dataset'],'seed':case['seed'],**fold_scores,
                       'delta':fold_scores['feedback']-fold_scores['blind']})
    by_dataset={name:mean(r['delta'] for r in scores if r['dataset']==name) for name in study.DATASETS}
    average=mean(by_dataset.values())
    gate=average>=.002 and sum(d>TOLERANCE for d in by_dataset.values())>=2
    trace=all(r['feedback_changed_allocation_turns'] for r in verified if r['arm']=='feedback')
    result={'pairs':scores,'mean_test_delta':average,'by_dataset':by_dataset,'test_gate_passed':gate,'trace_gate_passed':trace,
            'usage_usd':sum(r['usage_usd'] for r in verified),'budget_usd':sum(r['budget_usd'] for r in verified),
            'valid_plans':sum(r['valid_plans'] for r in verified),'unknown_requests':sum(r['unknown'] for r in verified),
            'known_responses':len(ids),'locked_selections_sha256':sha(lock)}
    write_json_atomic(BASE/'study_results.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
