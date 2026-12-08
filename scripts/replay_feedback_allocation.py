"""Evaluate closed-loop allocation on archived candidate measurements."""
from collections import Counter
from hashlib import sha256
from random import Random
from statistics import mean

from scripts.action_changes_v2 import effective_key
from scripts.budget_repair_v4 import completion
from scripts.feedback_allocation import choose
from scripts.grounded_suite import read, require, sha
from scripts.selection_v4 import study
from scripts.selection_v4.continue_timeout import combined_view
from src.proposers.llm_agent import make_dataset_summary
from src.schemas import ExperimentResult
from src.storage import write_json_atomic

ROOT = study.ROOT
BASE = ROOT/'artifacts/feedback_allocation'
TRIALS = 16
ORDERS = (17,31,53,79)


def make_bank(case,models):
    # Only configuration existence and identity enter the bank order.
    data = completion.study.bundle(case['data_id'],case['seed'])
    from scripts.verify_published_targets import split_fingerprint
    require(split_fingerprint(data['foldsets'])==case['foldsets_sha256'] and
            split_fingerprint(data['split'])==case['split_sha256'],'Bank split changed')
    bank = {}
    sources = {}
    for model in models:
        folder = study.folder_for(model,case)
        path = folder/'state.json'
        require(read(folder/'complete.json')['state_sha256']==sha(path),'State changed')
        sources[str(path.relative_to(ROOT))] = sha(path)
        for raw in read(path)['results']:
            result = ExperimentResult.from_dict(raw)
            identity = effective_key(result.config,data['metadata'])
            candidate_id = sha256(identity.encode()).hexdigest()[:16]
            scores = result.cv_scores['macro_f1'] if result.status=='success' else None
            if candidate_id in bank:
                prior = bank[candidate_id]
                if prior['scores'] is not None and scores is not None:
                    require(all(abs(a-b)<1e-12 for a,b in zip(prior['scores'],scores)),
                            'Equivalent configs have different measurements')
                # Keep the first observed result for each config, including failures.
                continue
            require(scores is None or len(scores)==9,'Invalid repeated folds')
            bank[candidate_id]={'id':candidate_id,'family':result.config.model_id,'scores':scores,
                                'baseline':not bank,'config':result.config.to_dict()}
    return list(bank.values()),sources


def run(bank,order,with_feedback):
    rng = Random(order)
    shuffled = bank[1:]
    rng.shuffle(shuffled)
    catalogue = [{k:r[k] for k in ('id','family')} for r in [bank[0],*shuffled]]
    outcomes = {r['id']:r['scores'] for r in bank}
    tried = {}
    history=[]
    for turn in range(TRIALS):
        candidate,reason = choose(catalogue,tried,tried if with_feedback else None)
        before = max((mean(scores) for scores in tried.values() if scores is not None), default=None)
        result = outcomes[candidate['id']]
        history.append({'turn':turn+1,'action':candidate,'decision':reason,
                        'observed_cv':mean(result) if result is not None else None,
                        'best_before':before})
        tried[candidate['id']] = result
    best_id = max((i for i in tried if tried[i] is not None),key=lambda i:mean(tried[i]))
    return {'best_id':best_id,'best_cv':mean(tried[best_id]),'history':history}


def main():
    combined_view()
    contract = study.contract()
    rows,sources = [],{}
    for case in contract['cases']:
        bank,paths=make_bank(case,('reference','nano','mini41'))
        sources.update(paths)
        require(len(bank)>=TRIALS and len({x['family'] for x in bank})==8,'Not enough archived actions')
        trials=[]
        for order in ORDERS:
            feedback=run(bank,order,True)
            blind=run(bank,order,False)
            require([a['action'] for a in feedback['history'][:8]]==
                    [a['action'] for a in blind['history'][:8]],'Warm-up differs')
            trials.append({'order':order,'feedback':feedback,'blind':blind,
                           'delta':feedback['best_cv']-blind['best_cv']})
        row={'case_id':case['id'],'data_id':case['data_id'],'seed':case['seed'],
             'bank':bank,'trials':trials,'mean_delta':mean(r['delta'] for r in trials)}
        rows.append(row)
        print(case['id'],len(bank),round(row['mean_delta'],6),flush=True)
    values=[t['delta'] for r in rows for t in r['trials']]
    counts=Counter('win' if d>1e-12 else 'loss' if d< -1e-12 else 'tie' for d in values)
    summary={'cases':len(rows),'order_pairs':len(values),'mean_delta':mean(values),'counts':dict(counts),
             'by_dataset':{str(i):mean(r['mean_delta'] for r in rows if r['data_id']==i)
                           for i in sorted({r['data_id'] for r in rows})}}
    write_json_atomic(BASE/'replay.json',{'scope':'retrospective measured bank; 9-fold CV of search; configurations previously proposed by agents that saw feedback',
        'trials_per_arm':TRIALS,'orders':list(ORDERS),'summary':summary,'rows':rows,'source_sha256':sources,'api_calls':0})
    print(summary,flush=True)


if __name__=='__main__':
    main()
