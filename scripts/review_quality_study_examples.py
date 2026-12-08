"""Fixed-position development illustrations; no LLM judging or API requests."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.grounded_suite import read,sha
from src.storage import write_json_atomic
BASE=ROOT/'artifacts/quality_study_v1'

def main():
    samples=[]
    for data_id in (43,1068,1467):
        path=BASE/f'sessions/openml_{data_id}_seed_42/with_feedback/repeat_1/state.json'
        state=read(path)
        for turn in (10,20):
            e=next(x for x in state['events'] if x['turn']==turn and x['status']=='executed')
            before=state['results'][:turn-1];current=state['results'][turn-1]
            incumbent=max((r for r in before if r['status']=='success'),key=lambda r:r['mean_cv_macro_f1'])
            basis=[r for r in before if r['experiment_id'] in e['decision']['basis_ids']]
            following=next(x for x in state['events'] if x['turn']==turn+1 and x['status']=='executed')
            following_result=state['results'][turn]
            samples.append({'data_id':data_id,'turn':turn,'state_path':str(path.relative_to(ROOT)),'state_sha256':sha(path),
                'decision':e['decision'],'executed_config':current['config'],
                'latest_before':before[-1]['experiment_id'],'incumbent_before':incumbent['experiment_id'],
                'incumbent_cv_before':incumbent['mean_cv_macro_f1'],'experiment_cv':current['mean_cv_macro_f1'],
                'gain_over_incumbent':current['mean_cv_macro_f1']-incumbent['mean_cv_macro_f1'],
                'following_decision':following['decision'],'following_config':following_result['config'],
                'following_cv':following_result['mean_cv_macro_f1'],
                'basis':[{k:r[k] for k in ('experiment_id','config','mean_cv_macro_f1','mean_train_macro_f1')} for r in basis]})
    write_json_atomic(BASE/'fixed_decision_examples.json',{'sampling_rule':'All three pilot datasets, seed42/repeat1, accepted turn10 and turn20; illustrations only, not an unbiased reasoning score',
        'test_access':False,'api_calls':0,'examples':samples,
        'manual_findings':[
            {'data_id':43,'turn':10,'finding':'ExtraTrees train-CV gap is about 0.204, yet rationale suggests underfitting as reason to increase depth/capacity. This gap does not establish underfitting; the proposed trial underperformed incumbent. A failed hypothesis alone is not an invalid action.'},
            {'data_id':1068,'turn':20,'finding':'Reflection calls turn_17 the latest supplied result; turn_19 was the latest executed result. turn_17 was the incumbent. Reference validity does not validate this prose claim.'}
        ]})
    print(json.dumps([{'data_id':s['data_id'],'turn':s['turn'],'gain':s['gain_over_incumbent']} for s in samples]))

if __name__=='__main__':main()
