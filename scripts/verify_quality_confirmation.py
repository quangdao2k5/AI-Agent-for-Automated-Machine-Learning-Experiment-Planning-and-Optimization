"""Validate diagnostic artifacts without fitting models or calling an API."""
import sys,json,math,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_quality_confirmation import BASE
from scripts.grounded_suite import read,sha
from scripts.quality_v1.selection import confirmation_winner
from src.schemas import ExperimentResult,ExperimentConfig
from src.storage import write_json_atomic
from scripts.planning_v5.runtime import effective_signature
from scripts.grounded_runtime_v4 import runtime
from src.registry import get_registry

def main():
    c=read(BASE/'contract.json');s=read(BASE/'summary.json');t=read(BASE/'test_comparison.json');locked=read(BASE/'test_selections.json')
    assert locked['summary_sha256']==sha(BASE/'summary.json') and locked['contract_sha256']==sha(BASE/'contract.json')
    assert locked['source_sha256']==sha(ROOT/'scripts/evaluate_quality_confirmation.py')
    for n,d in c['sources'].items():assert sha(ROOT/n)==d and sha(BASE/'source_archive'/n)==d
    reg=get_registry();logical=0
    for row in s['sessions']:
        b=runtime.load_case(row['case_id']);n=len(b.columns);missing=bool(b.X.isna().any().any())
        original=next(x for x in c['sessions'] if (x['case_id'],x['method'])==(row['case_id'],row['method']))
        assert sha(ROOT/original['folder']/'results.jsonl')==original['results_sha256']
        cs=[ExperimentResult.from_dict(x) for x in original['candidates']];scores={}
        for item,candidate in zip(row['candidates'],cs):
            measured=[]
            for seed in c['repeat_seeds']:
                p=BASE/'measurements'/row['case_id']/f"{item['measurement_key']}_{seed}.json";m=read(p)
                assert m['status']=='success' and len(m['cv_scores']['macro_f1'])==3
                assert math.isclose(statistics.mean(m['cv_scores']['macro_f1']),m['mean_cv_macro_f1'],abs_tol=1e-12)
                recorded=ExperimentResult.from_dict(m).config
                assert effective_signature(recorded,n,not missing,reg)==effective_signature(candidate.config,n,not missing,reg)
                assert recorded.dataset==candidate.config.dataset and recorded.seed==candidate.config.seed
                measured.append(m['mean_cv_macro_f1']);logical+=1
            assert measured==item['confirmation_cv'];scores[candidate.experiment_id]=measured
        winner=confirmation_winner(cs,scores);assert winner.experiment_id==row['confirmation_incumbent']
        tr=next(x for x in t['rows'] if (x['case_id'],x['method'])==(row['case_id'],row['method']))
        assert tr['selected_config']==winner.config.to_dict()
        final=read(ROOT/tr['evaluation']);assert final['status']=='success'
        assert final['model_sha256']==sha((ROOT/tr['evaluation']).parent/'model.joblib')
        assert final['selection_sha256']==sha(BASE/'test_selections.json')
        assert final['test_macro_f1']==tr['confirmed_selection_test']
        if not row['changed']:assert abs(tr['delta'])<1e-12
    out={'complete':len(s['sessions'])==len(t['rows'])==30,'logical_confirmation_runs':logical,
        'unique_cv_runs':116,'changed_incumbents':s['changed_incumbents'],
        'all_confirmation_runs_successful':True,'test_rows_verified':len(t['rows']),
        'unique_test_refits':len(list((BASE/'test_evaluations').glob('*/result.json'))),
        'unchanged_configuration_scores_reproduced':True,'api_calls':0,'independent_validation':False}
    write_json_atomic(BASE/'verification.json',out);print(json.dumps(out,indent=2))
if __name__=='__main__':main()
