"""Offline, matched payload examples from one historical state; no API calls."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.quality_v1.feedback import context,response_schema,SYSTEM
from scripts.run_budget_calibration import read_rows
from scripts.grounded_suite import read,sha
from src.schemas import ExperimentResult
from src.registry import get_registry
from src.storage import write_json_atomic
folder=ROOT/'artifacts/planning_v5/sessions/case_1464_42_maximize'
history=[ExperimentResult.from_dict(r) for r in read_rows(folder/'results.jsonl')[:8]]
meta=read(folder/'dataset_summary.json')
base=ROOT/'artifacts/quality_confirmation_v1/matched_feedback';base.mkdir(exist_ok=True)
schema=response_schema(get_registry())
for enabled in [False,True]:
    payload={'system':SYSTEM,'response_schema':schema,'context':context(history,meta,16,feedback=enabled)}
    write_json_atomic(base/('with_feedback.json' if enabled else 'without_feedback.json'),payload)
a=read(base/'with_feedback.json');b=read(base/'without_feedback.json')
assert a['system']==b['system'] and a['response_schema']==b['response_schema']
for key in a['context']:
    if key!='experiment_feedback':assert a['context'][key]==b['context'][key]
write_json_atomic(base/'verification.json',{'same_system_prompt':True,'same_response_schema':True,'only_input_difference':'experiment_feedback',
  'source_results_sha256':sha(folder/'results.jsonl'),'historical_state_only':True,'live_ablation_executed':False,
  'sources':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/quality_v1/feedback.py']}})
print('Matched payloads exported and verified; no API calls')
