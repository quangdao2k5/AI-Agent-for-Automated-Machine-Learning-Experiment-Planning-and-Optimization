"""Export fixed samples from completed sessions; scores are explicit assessor annotations."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import main_benchmark as b


def pending():
    path=b.BASE/'rubric_reviews.json'
    graded={r['sample_id'] for r in b.read(path)} if path.exists() else set()
    plan=b.read(b.PLAN)
    for cid in plan['case_ids']:
        for method in ['llm_agent','llm_no_feedback']:
            folder=b.BASE/'sessions'/cid/method
            if not (folder/'summary.json').exists() or b.read(folder/'summary.json')['status'] not in b.TERMINAL:continue
            history=[b.ExperimentResult.from_dict(r) for r in b.read_rows(folder/'results.jsonl')]
            entries=b.read_rows(folder/'decisions.jsonl');selected={k for k in (2,10,20) if len(history)>=k}
            for failure in (False,True):
                for slot in range(3,len(history)+1):
                    last=history[slot-2];best=b.get_best_so_far(history[:slot-2])
                    if (last.status!='success') if failure else (last.status=='success' and last.mean_cv_macro_f1<=best.mean_cv_macro_f1):
                        selected.add(slot);break
            output=[]
            for slot in sorted(selected):
                sid=cid+':'+method+':'+str(slot)
                if sid in graded:continue
                result=history[slot-1];e=next(e for e in entries if e.get('experiment_id')==result.experiment_id and e['status']=='executed')
                prev=next((x for x in entries if x.get('experiment_id')==history[slot-2].experiment_id and x.get('decision')),None)
                following=next((x for x in entries if slot<len(history) and x.get('experiment_id')==history[slot].experiment_id and x.get('decision')),None)
                last=history[slot-2];best=b.get_best_so_far(history[:slot-1])
                output.append({'sample_id':sid,'decision_id':e['decision_id'],'experiment_id':result.experiment_id,
                    'budget_remaining':e['budget_remaining'],'decision':e['decision'],
                    'previous_expectation':{k:prev['decision'][k] for k in ('hypothesis','expected_outcome','conditional_plan')} if prev else None,
                    'following_reflection':following['decision'].get('reflection') if following else None,
                    'latest_result':{'id':last.experiment_id,'status':last.status,'cv':last.mean_cv_macro_f1,'train':last.mean_train_macro_f1,'config':last.config.to_dict()},
                    'incumbent':{'id':best.experiment_id,'cv':best.mean_cv_macro_f1,'train':best.mean_train_macro_f1,'config':best.config.to_dict()},
                    'result_cv':result.mean_cv_macro_f1})
            if output:
                print(json.dumps({'case_id':cid,'method':method,'dataset':b.read(folder/'dataset_summary.json'),'samples':output},ensure_ascii=False))
                return
    print('No unreviewed completed sessions')


if __name__=='__main__':
    from scripts.main_benchmark_recovery import reporting_mode
    reporting_mode()
    pending()
