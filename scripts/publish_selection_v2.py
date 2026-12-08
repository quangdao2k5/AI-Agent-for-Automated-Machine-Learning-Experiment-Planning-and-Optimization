"""Write reproducible evidence tables and selected model after complete v2 accounting."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from src.storage import write_json_atomic
BASE=ROOT/'artifacts/week7/model_selection_v2'
NAMES={'reference':'GPT-5 mini low','mini41':'GPT-4.1 mini','nano':'GPT-5.4 nano low'}

def main():
    data=read(BASE/'analysis.json');old=read(ROOT/'artifacts/week7/model_selection_v1/analysis.json')
    contract=read(BASE/'extension_contract.json');cost=read(BASE/'cost.json');policy=read(ROOT/'configs/grounded_cost_policy_v2.json')
    assert data['complete'] and len(data['cases'])==18 and all(r['within_caps'] for r in data['ranking'])
    assert data['policy_sha256']==sha(ROOT/'configs/grounded_cost_policy_v2.json')
    for name,digest in contract['source_hashes'].items():
        assert sha(ROOT/name)==digest and sha(BASE/'source_archive'/name)==digest
    for name,digest in contract['parent_files'].items():assert sha(ROOT/contract['parent']/name)==digest
    folder=BASE/'live/mini41/case_15_42_maximize'
    assert (folder/'results.jsonl').read_bytes().startswith((ROOT/contract['parent']/'results.jsonl').read_bytes())
    calls=read_rows(BASE/'ledger.jsonl');assert len(calls)==4 and all(c['status']=='response' and not c.get('budget_anomaly') for c in calls)
    assert cost['study_upper_usd']<=5 and cost['upper_usd']<=.05
    text=['# Benchmark LLM dưới policy v2 — từng case','',
          'Replay tuần tự theo guard; không dùng kết quả sau bước đầu tiên không đủ ngân sách. Chỉ 4 response mới; lịch sử v1 giữ nguyên.','',
          '| Model | Case | Cap v2 USD | Số response v1 → v2 | Chi phí tiền tố v2 USD | Best CV | Dừng |',
          '| --- | --- | ---: | ---: | ---: | ---: | --- |']
    for c in data['cases']:
        previous=next(x for x in old['cases'] if x['model']==c['model'] and x['case_id']==c['case_id'])
        path='../../../'+c['folder']+'/decisions.jsonl'
        text.append(f"| {NAMES[c['model']]} | [{c['case_id']}]({path}) | {c['cap_usd']:.3f} | {previous['calls']} → {c['calls']} | {c['upper_usd']:.8f} | {c['best_cv']:.6f} | {c['status']} |")
    (BASE/'RESULTS.md').write_text('\n'.join(text)+'\n')
    write_json_atomic(BASE/'verification.json',{'cases':18,'completed_accounting':True,'all_prefixes_within_caps':True,
        'old_sources_and_parent_hashes_match':True,'extension_preserved_20_result_prefix':True,
        'new_responses':4,'new_ml_results':2,'new_rejected_responses':2,'new_unknown_requests':0,
        'profile_note':'per-model retrospective token-envelope fit on original source logs; all 4 live responses stayed inside estimate',
        'weights':data['weights'],'reasoning_semantics_scored':False,'study_upper_usd':cost['study_upper_usd']})
    winner=data['ranking'][0];plan=read(ROOT/'configs/model_selection_v1.json')
    specs={'reference':policy['model'],**plan['models']}
    selected={'version':'selected-llm-v2','decision_date':'2026-11-16','status':'selected_for_next_runs_not_main_benchmark_rerun',
        'model':specs[winner['model']],'runtime':'grounded-derived-v4','max_completion_tokens':4000,'max_ml_slots':24,
        'policy_path':'configs/grounded_cost_policy_v2.json','policy_sha256':sha(ROOT/'configs/grounded_cost_policy_v2.json'),
        'caps_usd':{g:v['cap_usd'] for g,v in policy['groups'].items()},'weights':data['weights'],
        'evidence':'artifacts/week7/model_selection_v2/analysis.json','evidence_sha256':sha(BASE/'analysis.json'),
        'input_profile':read(BASE/'profiles.json')[winner['model']],
        'score':winner['total'],'scope':'best observed T50/G30/V20 among three snapshots on same six cases; causal prefix replay plus one extension; no reasoning-superiority claim',
        'shared_budget_authorization_usd':5,'shared_study_upper_usd':cost['study_upper_usd']}
    p=ROOT/'configs/selected_llm_v2.json'
    if p.exists():assert read(p)==selected
    else:write_json_atomic(p,selected)
    print('Verified 18 cases. Selected',NAMES[winner['model']],winner['total'])

if __name__=='__main__':main()
