import json
import unittest
from copy import deepcopy
from pathlib import Path
from scripts.action_changes_v1 import build_actions,differences
from scripts.planning_v6.decision import key
from src.llm.integrity import decode_config
from src.registry import get_registry
from src.schemas import ExperimentResult
from src.validator import validate_config


class ActionChangesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        state=json.loads(Path('artifacts/quality_study_v1/sessions/openml_43_seed_42/with_feedback/repeat_1/state.json').read_text())
        cls.h=[ExperimentResult.from_dict(r) for r in state['results'][:9]]
        cls.meta=state['events'][0]['supplied']['dataset']

    def test_deterministic_valid_unique_and_untried(self):
        original=deepcopy([r.to_dict() for r in self.h]);a=build_actions(self.h,self.meta,100)
        self.assertEqual(a,build_actions(self.h,self.meta,100))
        self.assertEqual(original,[r.to_dict() for r in self.h])
        seen={key(r.config,self.meta) for r in self.h}
        for x in a['actions']:
            cfg=decode_config(x['config'],get_registry())
            self.assertTrue(validate_config(cfg,get_registry(),100).is_valid)
            self.assertNotIn(key(cfg,self.meta),seen);seen.add(key(cfg,self.meta))

    def test_declared_edits_match_execution(self):
        a=build_actions(self.h,self.meta,100);parent=decode_config(a['incumbent_config'],get_registry())
        for x in a['actions']:
            cfg=decode_config(x['config'],get_registry())
            self.assertEqual(x['changes'],differences(parent,cfg))
            if x['kind']=='single_setting':self.assertEqual(len(x['changes']),1)
            else:
                self.assertNotEqual(cfg.model_id,parent.model_id)
                self.assertEqual(cfg.hyperparameters,get_registry().get_model_spec(cfg.model_id).defaults)

    def test_all_other_permitted_families_remain_possible(self):
        a=build_actions(self.h,self.meta,100)
        models={x['config']['model_id'] for x in a['actions']}
        self.assertEqual(models,set(get_registry().get_model_ids()))


if __name__=='__main__':unittest.main()
