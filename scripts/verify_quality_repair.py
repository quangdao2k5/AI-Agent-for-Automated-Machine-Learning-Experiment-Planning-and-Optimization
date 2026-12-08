"""Verify development repair results; no model fitting and no API calls."""
import json,sys,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.confirm_selection_quality_v2 import BASE,freeze
from scripts.run_planning_v6 import BASE as V6
from scripts.grounded_suite import read,sha,validate_result_context
from src.storage import write_json_atomic


def main():
    c=freeze();rows=[];verified=0
    for case in c['cases']:
        a=read(BASE/'audit'/f"{case['case_id']}.json")
        locks=BASE/'audit_locks'/f"{case['case_id']}.json"
        assert sha(locks)==a['lock_sha256']
        for name,digest in read(locks).items():assert sha(ROOT/name)==digest
        for row in a['rows']:
            values=[]
            for tag,m in zip(a['folds'],row['measurements']):
                assert sha(ROOT/m['path'])==m['sha256']
                result=read(ROOT/m['path']);validate_result_context(result,case['data_id'],case['seed'],{'cv_folds':a['folds'][tag]})
                assert result['mean_cv_macro_f1']==m['score'];values.append(m['score']);verified+=1
            assert row['audit_cv']==sum(values)/2
            rows.append(row)
    assert len(rows)==42
    groups={}
    for row in rows:groups.setdefault((row['version'],row['method'],row['selection']),[]).append(row['audit_cv'])
    means=[{'version':v,'method':m,'selection':s,'mean_audit_cv':statistics.mean(values),'cases':len(values)} for (v,m,s),values in groups.items()]
    dev=read(V6/'development_comparison.json');assert dev['completed_v6']==6 and dev['all_audits_passed']
    for row in dev['audits']:assert row['results']==24 and row['rejected']==0
    for case in c['cases']:
        for s in [x['session'] for x in c['sessions'] if x['version']=='v6' and x['session']['case_id']==case['case_id']]:
            st=read(V6/'sessions'/s['id']/'state.json')
            for raw in st['results']:validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':case['split']['cv_folds']})
    out={'passed':True,'scope':'development only, seed 42, one repeat; no test evaluation',
         'v6_sessions':6,'v6_search_results':144,'v6_rejected_outputs':0,'audit_rows':len(rows),
         'audit_measurements_verified':verified,'group_means':means,'usage_usd':dev['usage_usd'],
         'api_calls_in_verification':0,'independent_generalization_claim':False}
    write_json_atomic(BASE/'verification.json',out);print(json.dumps(out,indent=2))

if __name__=='__main__':main()
