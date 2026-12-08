import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch,MagicMock
from scripts import run_feedback_v8_probe as probe
from scripts.planning_v8 import decision as v8
from scripts.matched_v1.data import bundle
from src.schemas import ExperimentResult
from src.storage import write_json_atomic
from src.proposer import ProposerBudgetExhausted


class ProbeDurabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent=probe.read(probe.OLD/'contract.json')
        cls.case=next(c for c in cls.parent['cases'] if c['case_id']=='openml_1068_seed_42')
        cls.b=bundle(1068,42)
        cls.source=probe.OLD/'sessions/openml_1068_seed_42/with_feedback/repeat_1/state.json'
        state=probe.read(cls.source)
        cls.history=[ExperimentResult.from_dict(r) for r in state['results'][:19]]
        cls.task={'id':'test','case_id':cls.case['case_id'],'prefix':19,'arm':'v8_feedback','source':str(cls.source.relative_to(probe.ROOT))}
        cls.contract={'cases':[cls.case],'tasks':[cls.task],'model':cls.parent['model'],'profile':cls.parent['profile'],
                      'case_caps':{cls.case['case_id']:.104},'stage_cap_usd':.104,'max_output_tokens':4000,'max_attempts_per_task':2}
        m,s,c=v8.build_request(cls.history,cls.b['metadata'],feedback=True)
        decision=dict(next(e['decision'] for e in state['events'] if e['turn']==20 and e['status']=='executed'))
        decision['observation']=v8.observation(cls.history,True)
        cls.event={'status':'response','messages':m,'schema':s,'context':c,'raw_response':json.dumps(decision),'response_id':'fixture'}

    def test_resume_saved_response_never_calls_again(self):
        with TemporaryDirectory() as td,patch.object(probe,'BASE',Path(td)),patch.object(probe,'bundle',return_value=self.b),patch.object(probe,'RequestBudgetClient') as client:
            p=Path(td)/'tasks/test/decision.json'
            write_json_atomic(p,{'task':self.task,'attempts':[self.event],'status':'pending'})
            probe.calls(self.contract)
            client.return_value.chat.assert_not_called()
            self.assertEqual(probe.read(p)['status'],'accepted')

    def test_unresolved_request_never_retried(self):
        with TemporaryDirectory() as td,patch.object(probe,'BASE',Path(td)),patch.object(probe,'bundle',return_value=self.b),patch.object(probe,'RequestBudgetClient') as client:
            p=Path(td)/'tasks/test/decision.json'
            write_json_atomic(p,{'task':self.task,'attempts':[{'status':'requesting'}],'status':'pending'})
            with self.assertRaisesRegex(RuntimeError,'Unresolved request'):probe.calls(self.contract)
            client.return_value.chat.assert_not_called()

    def test_budget_stop_is_durable(self):
        with TemporaryDirectory() as td,patch.object(probe,'BASE',Path(td)),patch.object(probe,'bundle',return_value=self.b),patch.object(probe,'RequestBudgetClient') as client:
            client.return_value.chat.side_effect=ProposerBudgetExhausted('fixture cap')
            probe.calls(self.contract);probe.calls(self.contract)
            self.assertEqual(client.return_value.chat.call_count,1)
            self.assertEqual(probe.read(Path(td)/'tasks/test/decision.json')['status'],'budget_exhausted')


if __name__=='__main__':unittest.main()
