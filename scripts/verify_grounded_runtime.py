"""Offline preflight of every frozen case; chat is deliberately unavailable."""
import json,sys
from dataclasses import replace
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.grounded_runtime.runner import load_case,make_agent
from scripts.grounded_suite import read
from src.llm.client import LLMUsageTracker
from src.storage import write_json_atomic

class NoNetworkClient:
    model='offline-preflight'
    tracker=LLMUsageTracker()
    audit_callback=None
    def settings(self):return {'model':self.model}
    def chat(self,*args,**kwargs):raise AssertionError('Offline verification must not call API')


def main():
    cases=read(ROOT/'configs/grounded_requests_v2.json')['cases'];cache={};rows=[]
    for e in cases:
        r=e['request'];key=(r['dataset'],r['seed'])
        if key not in cache:cache[key]=load_case(r['request_id'])
        bundle=replace(cache[key],case=e)
        assert r['baseline_cv']==bundle.baseline.mean_cv_macro_f1
        assert e['metadata']==cache[key].case['metadata']
        agent=make_agent(bundle,NoNetworkClient());messages=agent._build_messages([bundle.baseline],23)
        wire=json.dumps(messages,ensure_ascii=False)
        assert not any(key in wire for key in ['witness_config','reference_cv','source_kind','result_file'])
        if 'target_cv' in r:assert str(r['target_cv']) in wire
        rows.append({'case_id':r['request_id'],'group':e['group'],'role':r['role'],
                     'prompt_characters':sum(len(m['content']) for m in messages),'development_samples':len(bundle.X),
                     'folds':len(bundle.folds),'no_witness_fields':True,'test_evaluated':False})
    result={'verified_cases':len(rows),'dataset_seed_pairs':len(cache),'new_llm_calls':0,'rows':rows}
    write_json_atomic(ROOT/'artifacts/week7/grounded_runner_v1/all_cases_preflight.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='rows'}))

if __name__=='__main__':main()
