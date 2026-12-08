"""Freeze all 45 CV selections before any changed test refit; reuse identical models."""
import sys,json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.audit_main_v2 import audit,BASE,b

def main():
    a=audit();assert len(a['runs'])==45 and not any(r['needs_extension'] for r in a['runs'])
    contract={'analysis_sha256':b.sha(BASE/'analysis.json'),'policy_sha256':a['policy_sha256'],
        'selection_rule':'CV incumbent of admissible contiguous prefix. Test cannot influence selection or continuation.',
        'selections':[{k:r[k] for k in ['case_id','method','selected_config','best_cv','retained_result_ids']} for r in a['runs']],
        'sources':{str(p.relative_to(ROOT)):b.sha(p) for p in [Path(__file__),ROOT/'scripts/audit_main_v2.py']}}
    cp=BASE/'contract.json'
    if cp.exists():assert b.read(cp)==contract
    else:b.write_json_atomic(cp,contract)
    for n in contract['sources']:
        p=BASE/'source_archive'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/n).read_bytes())
    b.BASE=BASE;b.TERMINAL.add('v2_budget_stop');rows=[]
    for r in a['runs']:
        parent=ROOT/r['parent'];folder=BASE/'evaluations'/r['case_id']/r['method'];folder.mkdir(parents=True,exist_ok=True)
        if r['test_reusable']:
            original=b.read(parent/'final_evaluation.json')
            final={**original,'reuse_from':str((parent/'final_evaluation.json').relative_to(ROOT)),
                'source_final_sha256':r['source_final_sha256'],'v2_contract_sha256':b.sha(cp)}
            b.write_json_atomic(folder/'final_evaluation.json',final)
        else:
            history=b.read_rows(ROOT/r['folder']/'results.jsonl');ids=set(r['retained_result_ids'])
            selected=[h for h in history if h['experiment_id'] in ids]
            (folder/'results.jsonl').write_text(''.join(json.dumps(h)+'\n' for h in selected))
            manifest=b.read(parent/'session.json');manifest['status']=r['status'];b.write_json_atomic(folder/'session.json',manifest)
            print('Refit/test changed CV incumbent',r['case_id'],r['method'],flush=True)
            final=b.final_test(folder)
        assert final['status']=='success' and final['selected_config']==r['selected_config']
        rows.append({**r,'test_macro_f1':final['test_macro_f1'],'evaluation':str((folder/'final_evaluation.json').relative_to(ROOT))})
    aggregates=[]
    for did in ['openml_1063','openml_1464','openml_1494']:
        for method in b.read(b.PLAN)['methods']:
            rr=[r for r in rows if r['dataset']==did and r['method']==method]
            aggregates.append({'dataset':did,'method':method,'n':len(rr),**{k:{'mean':statistics.mean(r[k] for r in rr),'std':statistics.stdev(r[k] for r in rr)} for k in ['best_cv','test_macro_f1']}})
    pairs={}
    for comparator in ['optuna_tpe','llm_no_feedback']:
        ds=[]
        for r in rows:
            if r['method']=='llm_agent':
                other=next(o for o in rows if o['case_id']==r['case_id'] and o['method']==comparator)
                ds.append(r['test_macro_f1']-other['test_macro_f1'])
        pairs[comparator]={'mean_test_delta':statistics.mean(ds),'win_tie_loss':[sum(d>1e-12 for d in ds),sum(abs(d)<=1e-12 for d in ds),sum(d< -1e-12 for d in ds)]}
    out={'complete':True,'runs':rows,'aggregates':aggregates,'paired_test':pairs,'cost':b.read(BASE/'cost.json'),
        'test_reused':sum(r['test_reusable'] for r in rows),'test_refitted':sum(not r['test_reusable'] for r in rows),
        'test_previously_seen':True,'fresh_independent_benchmark':False}
    b.write_json_atomic(BASE/'summary.json',out)
    print(json.dumps({k:v for k,v in out.items() if k not in ['runs','aggregates']},indent=2))

if __name__=='__main__':main()
