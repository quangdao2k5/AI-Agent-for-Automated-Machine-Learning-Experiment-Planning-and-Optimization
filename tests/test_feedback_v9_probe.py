import json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from scripts import run_feedback_v9_probe as p
from src.storage import write_json_atomic
from src.proposer import ProposerBudgetExhausted


class DurableActionProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent=p.read(p.PARENT/'contract.json');cls.case=parent['cases'][0]
        cls.task=next(t.copy() for t in parent['tasks'] if t['arm']=='v8_feedback')
        cls.task.update(id='test',arm='with_feedback',repeat=1)
        cls.b=p.bundle(cls.case['data_id'],cls.case['seed']);h=p.history(cls.task)
        m,s,ctx=p.policy.build_request(h,cls.b['metadata'],feedback=True);action=p.policy.pool(h,cls.b['metadata'])[0]
        d={k:'Hypothesis' for k in ('hypothesis','rationale','reflection','expected_outcome','next_plan')}
        d.update(action_id=action['action_id'],basis_ids=[action['reference_id']],observation=p.policy.v8.observation(h,True))
        cls.event={'status':'response','messages':m,'schema':s,'context':ctx,'raw_response':json.dumps(d),'response_id':'fixture'}
        cls.c={'cases':[cls.case],'tasks':[cls.task],'case_caps':{cls.case['case_id']:.089},'stage_cap_usd':.089,
               'model':parent['model'],'profile':parent['profile'],'max_stage_api_attempts':4,'max_attempts':2}

    def test_saved_response_resumes_without_api(self):
        with TemporaryDirectory() as td,patch.object(p,'BASE',Path(td)),patch.object(p,'RequestBudgetClient') as client:
            path=Path(td)/'tasks/test/decision.json';write_json_atomic(path,{'task':self.task,'status':'pending','attempts':[self.event]})
            p.calls(self.c);client.return_value.chat.assert_not_called();self.assertEqual(p.read(path)['status'],'accepted')

    def test_unresolved_request_not_retried(self):
        with TemporaryDirectory() as td,patch.object(p,'BASE',Path(td)),patch.object(p,'RequestBudgetClient') as client:
            path=Path(td)/'tasks/test/decision.json';write_json_atomic(path,{'task':self.task,'status':'pending','attempts':[{'status':'requesting'}]})
            with self.assertRaisesRegex(RuntimeError,'Unresolved'):p.calls(self.c)
            client.return_value.chat.assert_not_called()

    def test_budget_stop_persists(self):
        with TemporaryDirectory() as td,patch.object(p,'BASE',Path(td)),patch.object(p,'RequestBudgetClient') as client:
            client.return_value.chat.side_effect=ProposerBudgetExhausted('fixture cap')
            p.calls(self.c);p.calls(self.c);self.assertEqual(client.return_value.chat.call_count,1)
            self.assertEqual(p.read(Path(td)/'tasks/test/decision.json')['status'],'budget_exhausted')


if __name__=='__main__':unittest.main()
