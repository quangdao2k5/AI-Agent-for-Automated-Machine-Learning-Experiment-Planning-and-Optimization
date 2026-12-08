"""Offline replay of requests, compiled actions, receipts and nine-fold measurements."""
import sys,hashlib
from dataclasses import replace
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import run_feedback_v9_probe as p
from scripts.selection_v2.guard import quote,admission


def main():
    c=p.freeze()
    for name,digest in {**c['source_sha256'],**c['input_sha256']}.items():assert p.sha(ROOT/name)==digest,name
    ledger=p.read_rows(p.BASE/'ledger.jsonl');cursor=0;accepted=0;rejected=0;stopped=0
    checked_contexts=set()
    assert len({r['response_id'] for r in ledger})==len(ledger)
    for t in c['tasks']:
        case=next(x for x in c['cases'] if x['case_id']==t['case_id']);b=p.bundle(case['data_id'],case['seed']);h=p.history(t)
        context_id=f"{t['case_id']}/prefix_{t['prefix']}"
        if context_id not in checked_contexts:
            altered=[replace(r,status='error',mean_cv_macro_f1=.999,mean_train_macro_f1=.001,
                             cv_scores={'macro_f1':[.999]*9},confusion_matrices=[[[1,2],[3,4]]]) for r in h]
            assert p.policy.pool(h,b['metadata'])==p.policy.pool(altered,b['metadata'])
            assert p.policy.build_request(h,b['metadata'],feedback=False)==p.policy.build_request(altered,b['metadata'],feedback=False)
            fm,fs,fc=p.policy.build_request(h,b['metadata'],feedback=True)
            bm,bs,bc=p.policy.build_request(h,b['metadata'],feedback=False)
            assert fs==bs and fm[0]==bm[0] and fc['actions']==bc['actions']
            checked_contexts.add(context_id)
        d=p.read(p.BASE/'tasks'/t['id']/'decision.json');errors=[]
        for a in d['attempts']:
            m,s,ctx=p.policy.build_request(h,b['metadata'],feedback=t['arm']=='with_feedback',validation_errors=errors)
            assert (m,s,ctx)==(a['messages'],a['schema'],a['context'])
            q=quote(m,s,{'model':c['model'],'max_output_tokens':4000},c['profile'])
            if a['status']=='budget_exhausted':
                cfg={'prior_ledgers':[],'stage_cap_usd':c['stage_cap_usd'],'shared_cap_usd':c['stage_cap_usd'],'max_stage_api_attempts':c['max_stage_api_attempts']}
                try:admission(p.ROOT,cfg,ledger[:cursor],t['case_id'],c['case_caps'][t['case_id']],q)
                except p.ProposerBudgetExhausted:stopped+=1;continue
                raise AssertionError('Unjustified budget stop')
            receipt=ledger[cursor];cursor+=1
            assert receipt['status']=='response' and not receipt.get('budget_anomaly')
            assert receipt['session']==t['case_id'] and receipt['request_quote']==q and receipt['model']==c['model']['id']
            if 'response_id' in a:assert a['response_id']==receipt['response_id']
            if 'raw_response' not in a:
                assert a['status']=='rejected' and a['error']=='Incomplete or refused output'
                errors.append(a['error']);rejected+=1;continue
            try:
                config,decision,audit=p.policy.validate_response(a['raw_response'],s,ctx,h,dataset=f"openml_{case['data_id']}",seed=case['seed'],experiment_id='chosen_action')
                verdict=p.validate_config(config,p.get_registry(),min(len(tr) for tr,_ in b['folds']))
                if not verdict.is_valid:raise ValueError('; '.join(verdict.errors))
            except (ValueError,KeyError,TypeError) as e:
                assert a['status']=='rejected' and a['error']==str(e);errors.append(str(e));rejected+=1;continue
            assert a['status']=='accepted' and d['status']=='accepted'
            assert config.to_dict()==d['config'] and decision==d['decision'] and audit==d['audit'];accepted+=1
        if d['status']!='accepted':continue
        cfg=p.decode_config(d['config'],p.get_registry());digest=hashlib.sha256(p.key(cfg,b['metadata']).encode()).hexdigest();parts=[]
        for tag,folds in {'primary':case['split']['cv_folds'],**case['confirmation_folds']}.items():
            path=p.BASE/'measurements'/case['case_id']/f'{digest}_{tag}.json';raw=p.read(path);provenance=p.read(path.with_suffix('.provenance.json'))
            if 'reused_from' in provenance:assert p.sha(ROOT/provenance['reused_from'])==provenance['sha256']
            if raw['status']=='success':p.validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':folds})
            r=p.ExperimentResult.from_dict(raw);assert p.key(r.config,b['metadata'])==p.key(cfg,b['metadata']);parts.append(r)
        rebuilt=p.aggregate(cfg,parts,0).to_dict();saved=p.read(p.BASE/'tasks'/t['id']/'result.json')
        for field in ('config','status','cv_scores','train_scores','mean_cv_macro_f1','confusion_matrices'):assert rebuilt[field]==saved[field]
    assert cursor==len(ledger)
    before=p.read(p.BASE/'results.json');p.report(c);assert before==p.read(p.BASE/'results.json')
    out={'accepted_decisions_verified':accepted,'rejected_responses_verified':rejected,'budget_stops_verified':stopped,
         'metric_independence_contexts_verified':len(checked_contexts),
         'receipts_verified':cursor,'source_files_verified':len(c['source_sha256']),
         'results_sha256':p.sha(p.BASE/'results.json'),'api_calls':0,'new_ml_fits':0,'test_access':False}
    p.write_json_atomic(p.BASE/'verification.json',out);print('PASS',out)


if __name__=='__main__':main()
