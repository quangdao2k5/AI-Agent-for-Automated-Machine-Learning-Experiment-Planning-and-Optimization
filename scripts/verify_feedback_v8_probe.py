"""Offline replay of the fixed-context probe; never calls API or trains ML."""
import sys
import hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import run_feedback_v8_probe as p
from scripts.selection_v2.guard import quote
from src.llm.integrity import decode_config
from src.registry import get_registry


def main():
    c=p.read(p.BASE/'contract.json')
    for name,digest in {**c['source_sha256'],**c['input_sha256']}.items():
        assert p.sha(ROOT/name)==digest, name
    ledger=p.read_rows(p.BASE/'ledger.jsonl')
    receipts={r['response_id']:r for r in ledger}
    assert len(receipts)==len(ledger) and all(r['status']=='response' and not r.get('budget_anomaly') for r in ledger)
    seen=set();accepted=0;rejected=0
    for t in c['tasks']:
        case=next(x for x in c['cases'] if x['case_id']==t['case_id']);b=p.bundle(case['data_id'],case['seed'])
        assert b['data']==case['data'] and b['split']==case['split']
        h=p.inputs(t);d=p.read(p.BASE/'tasks'/t['id']/'decision.json');errors=[]
        module=p.v7 if t['arm']=='v7_feedback' else p.v8
        for a in d['attempts']:
            m,s,ctx=module.build_request(h,b['metadata'],feedback=t['arm']!='v8_blind',previous_plans=[],validation_errors=errors)
            assert (m,s,ctx)==(a['messages'],a['schema'],a['context'])
            rid=a['response_id'];assert rid not in seen;seen.add(rid)
            receipt=receipts[rid]
            assert receipt['session']==t['case_id'] and receipt['model']==c['model']['id']
            assert receipt['request_quote']==quote(m,s,{'model':c['model'],'max_output_tokens':4000},c['profile'])
            try:
                config,decision,audit=module.validate_response(a['raw_response'],s,ctx,h,dataset=f"openml_{case['data_id']}",seed=case['seed'],experiment_id=f"probe_{t['prefix']}_{t['arm']}")
            except ValueError as e:
                assert a['status']=='rejected' and a['error']==str(e)
                rejected+=1;errors.append(str(e));continue
            assert a['status']=='accepted' and d['status']=='accepted'
            assert config==decode_config(d['config'],get_registry()) and decision==d['decision'] and audit==d['audit']
            accepted+=1
        assert d['status']=='accepted'  # all tasks in this release must have an actual result
        config=decode_config(d['config'],get_registry())
        digest=hashlib.sha256(p.key(config,b['metadata']).encode()).hexdigest();parts=[]
        for tag,folds in {'primary':case['split']['cv_folds'],**case['confirmation_folds']}.items():
            path=p.BASE/'measurements'/case['case_id']/f'{digest}_{tag}.json'
            raw=p.read(path);provenance=p.read(path.with_suffix('.provenance.json'))
            if 'reused_from' in provenance:assert p.sha(ROOT/provenance['reused_from'])==provenance['sha256']
            if raw['status']=='success':p.validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':folds})
            r=p.ExperimentResult.from_dict(raw);assert p.key(r.config,b['metadata'])==p.key(config,b['metadata'])
            parts.append(r)
        rebuilt=p.aggregate(config,parts,0).to_dict();actual=p.read(p.BASE/'tasks'/t['id']/'result.json')
        for field in ('config','status','cv_scores','train_scores','mean_cv_macro_f1','confusion_matrices'):
            assert rebuilt[field]==actual[field],field
    assert seen==set(receipts)
    saved=p.read(p.BASE/'results.json');p.report(c);assert saved==p.read(p.BASE/'results.json')
    result={'tasks_verified':accepted,'rejected_responses_verified':rejected,'receipts_verified':len(seen),
            'source_hashes_verified':len(c['source_sha256']),'input_states_verified':len(c['input_sha256']),
            'result_sha256':p.sha(p.BASE/'results.json'),'test_access':False,'new_api_calls':0,'new_ml_fits':0}
    p.write_json_atomic(p.BASE/'verification.json',result);print('PASS',result)


if __name__=='__main__':main()
