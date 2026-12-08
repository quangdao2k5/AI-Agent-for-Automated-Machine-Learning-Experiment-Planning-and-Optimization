"""Independent artifact, prefix, selection and budget checks for published matrix."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.rebenchmark_main_v2 import BASE,b

def main():
    s=b.read(BASE/'summary.json');contract=b.read(BASE/'contract.json');analysis=b.read(BASE/'analysis.json')
    assert b.sha(BASE/'analysis.json')==contract['analysis_sha256']
    for cp in [BASE/'extension_contract.json',BASE/'contract.json']:
        c=b.read(cp)
        for n,d in c['sources'].items():assert b.sha(ROOT/n)==d and b.sha(BASE/'source_archive'/n)==d
    recovery=b.read(BASE/'recovery_01/contract.json')
    assert recovery['source_sha256']==b.sha(BASE/'recovery_01/source.py')==b.sha(ROOT/'scripts/recover_main_v2.py')
    assert b.sha(BASE/'extension_contract.json')==recovery['original_contract_sha256']
    for n,d in b.read(BASE/'extension_contract.json')['parent_files'].items():assert b.sha(ROOT/n)==d
    assert len(s['runs'])==45 and len({(r['case_id'],r['method']) for r in s['runs']})==45
    for r in s['runs']:
        assert r['upper_usd']<=r['cap_usd']+1e-12 and not r['needs_extension']
        h=b.read_rows(ROOT/r['folder']/'results.jsonl');n=r['ml_results'];prefix=h[:n]
        assert [x['experiment_id'] for x in prefix]==r['retained_result_ids']
        best=b.get_best_so_far([b.ExperimentResult.from_dict(x) for x in prefix]);assert best.config.to_dict()==r['selected_config']
        final=b.read(ROOT/r['evaluation']);assert not final['selection_uses_test'] and final['selected_config']==r['selected_config'] and final['test_macro_f1']==r['test_macro_f1']
        if r['test_reusable']:
            old=b.read(ROOT/final['reuse_from']);assert final['source_final_sha256']==b.sha(ROOT/final['reuse_from']) and old['test_macro_f1']==final['test_macro_f1']
        else:assert final['model_sha256']==b.sha((ROOT/r['evaluation']).parent/'model.joblib') and final['contract_sha256']==b.sha(BASE/'contract.json')
        if r['folder']!=r['parent']:
            old=b.read_rows(ROOT/r['parent']/'results.jsonl');assert h[:len(old)]==old
    new=b.read_rows(BASE/'recovery_01/ledger.jsonl');unknown=b.read_rows(BASE/'ledger.jsonl')
    assert all(r['status']=='response' and not r.get('budget_anomaly') for r in new)
    assert len(unknown)==1 and unknown[0]['status']=='unknown'
    assert s['cost']['study_upper_usd']<=5 and abs(s['cost']['study_upper_usd']-float(b.prior_spend(ROOT,recovery['config'])+b.spend(new)))<1e-10
    out={'complete':True,'runs':45,'test_reused':s['test_reused'],'test_refitted':s['test_refitted'],
        'shortened_ml_prefixes':sum(r['ml_results']<r['old_ml_results'] for r in s['runs']),
        'extended_ml_prefixes':sum(r['ml_results']>r['old_ml_results'] for r in s['runs']),
        'new_responses':len(new),'new_ml_results':sum(max(0,r['ml_results']-r['old_ml_results']) for r in s['runs']),
        'new_unknown_requests':1,'all_scored_prefixes_within_caps':True,'original_sources_and_results_preserved':True,
        'test_selection_frozen_before_refit':True,'test_previously_seen':True,'fresh_independent_trial':False,
        'cost':s['cost'],'full_reasoning_rubric_regraded':False}
    b.write_json_atomic(BASE/'verification.json',out);print(json.dumps(out,indent=2))

if __name__=='__main__':main()
