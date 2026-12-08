"""Transport/termination amendment; no change to selected caps or planner inputs."""
import hashlib
import json
import runpy
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import run_request_policy_study_v2 as study
from scripts import recover_request_policy_validation as recovery
from scripts import recover_request_policy_v2 as base
from scripts.continue_budget_calibration import partial,bounded_costs
from scripts.run_budget_calibration import read_rows
from src.proposer import ProposerBudgetExhausted,ProposerFatalError
from src.storage import write_json_atomic

OUT=study.OUT
_client=study.cal.CalibrationClient
_agent=study.cal.LLMAgentProposer


def target_reached(prompt, history):
    marker='\nOptimization request (fixed before run):\n'
    if marker not in prompt:return False
    case=json.loads(prompt.split(marker,1)[1])
    scores=[r.mean_cv_macro_f1 for r in history if r.status=='success']
    return case['goal']=='target' and len(scores)>=2 and max(scores)>=case['target']


class PatientClient(_client):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self._client=self._client.with_options(timeout=180.,max_retries=0)
        self.request_timeout=180.


class StopAtTargetAgent(_agent):
    def propose(self,history,budget_remaining):
        if target_reached(self._system_prompt,history):
            raise ProposerBudgetExhausted('Requested target reached')
        return super().propose(history,budget_remaining)


def close_interrupted(task,config,cap):
    path=recovery.session_path(task,config)
    assert not (path/'summary.json').exists()
    # The ID stored in the path includes an infrastructure suffix if applicable.
    case={**task['case'],'id':path.parent.parent.name}
    sid=f"{case['id']}/seed_{task['seed']}/{config['model']['id']}"
    calls=[c for c in read_rows(OUT/'ledger.jsonl') if c['session']==sid]
    assert any(c['status']=='unknown' for c in calls)
    assert bounded_costs(calls,conservative=True)<=cap+1e-12
    files={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in path.rglob('*') if p.is_file()}
    row=partial(case,task['seed'],config['model'],OUT)
    entries=read_rows(path/'decisions.jsonl')
    row['duplicates']=sum(e.get('status')=='rejected' and e.get('rejection_reason')=='Duplicate configuration' for e in entries)
    row['invalid_configs']=sum(e.get('status')=='rejected' and e.get('rejection_reason')!='Duplicate configuration' for e in entries)
    row['usage_complete']=False
    row['conservative_cost_usd']=bounded_costs(calls,conservative=True)
    row['evaluation_basis']='Committed prefix; retain infrastructure failure without rerunning for quality.'
    write_json_atomic(path/'summary.json',row)
    all_path=OUT/'validation_interruptions.json'
    records=json.loads(all_path.read_text()) if all_path.exists() else {}
    assert sid not in records
    records[sid]={'session':sid,'preserved_files':files,
                  'calls_sha256':hashlib.sha256(json.dumps(calls,sort_keys=True).encode()).hexdigest(),
                  'summary_sha256':hashlib.sha256((path/'summary.json').read_bytes()).hexdigest(),
                  'known_cost_usd':row['cost_usd'],'conservative_usd':row['conservative_cost_usd']}
    write_json_atomic(all_path,records)
    return row


def run_task(task,config,cap):
    try:return recovery.run_task(task,config,cap)
    except ProposerFatalError as exc:
        if task['partition']!='validation' or str(exc) not in ('API failed: APITimeoutError','API failed: APIConnectionError'):
            raise
        return close_interrupted(task,config,cap)


def verify_protocol():
    recovery.verify_recovery()
    amendment=json.loads((OUT/'validation_execution_protocol.json').read_text())
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==amendment['script_sha256']
    assert hashlib.sha256((OUT/'operating_selected_caps.json').read_bytes()).hexdigest()==amendment['selected_caps_sha256']


if __name__=='__main__':
    verify_protocol()
    study.cal.CalibrationClient=PatientClient
    study.cal.LLMAgentProposer=StopAtTargetAgent
    study.session_path,study.run_task=recovery.session_path,run_task
    if '--operating' in sys.argv:
        base.session_path,base.run_task,base.verify_recovery=recovery.session_path,run_task,verify_protocol
        runpy.run_path(str(ROOT/'scripts/operating_request_caps.py'),run_name='__main__')
    else:study.main()
