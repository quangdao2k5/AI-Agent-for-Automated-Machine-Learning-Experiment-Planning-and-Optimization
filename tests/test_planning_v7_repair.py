import unittest,json,tempfile
from pathlib import Path
from types import SimpleNamespace
from scripts.planning_v7_repair.runner import run_llm
from scripts.planning_v7.repeated import BASE
from scripts.matched_v1.data import bundle
from scripts.grounded_suite import read
from src.storage import write_json_atomic
from src.schemas import ExperimentResult

class RepairTests(unittest.TestCase):
    def test_preserve_failed_prefix_and_use_remaining_slots_only(self):
        parent=read(BASE/'sessions/openml_43_seed_42/with_feedback/repeat_1/state.json')
        original=json.loads(json.dumps(parent));prefix=len(parent['events']);parent.update(status='running',event_prefix_count=prefix)
        calls=[]
        def chat(messages,response_schema):
            d={k:'Conditional test only' for k in ('hypothesis','rationale','expected_outcome','reflection','next_plan')}
            d.update(candidate_id=response_schema['properties']['candidate_id']['enum'][0],basis_ids=response_schema['properties']['basis_ids']['items']['enum'][:1]);calls.append(1)
            return SimpleNamespace(text=json.dumps(d),response_id='mock_'+str(len(calls)))
        def execute(cfg,*a,**kw):return ExperimentResult(cfg.experiment_id,cfg,'success',mean_cv_macro_f1=.5)
        with tempfile.TemporaryDirectory() as folder:
            write_json_atomic(Path(folder)/'state.json',parent)
            out=run_llm(parent['session'],{'data_id':43,'seed':42},bundle(43,42),ExperimentResult.from_dict(parent['results'][0]),folder,SimpleNamespace(chat=chat),executor=execute)
            self.assertEqual(len(calls),24-len(original['results']))
            self.assertEqual(out['events'][:prefix],original['events']);self.assertEqual(out['results'][:len(original['results'])],original['results'])
            self.assertEqual(len(out['results']),24)

if __name__=='__main__':unittest.main()
