import json
import unittest
from dataclasses import replace
from pathlib import Path
from scripts.planning_v9 import decision as v9
from src.schemas import ExperimentResult
from src.llm.integrity import decode_config
from src.registry import get_registry


class ActionSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s=json.loads(Path('artifacts/quality_study_v1/sessions/openml_43_seed_42/with_feedback/repeat_1/state.json').read_text())
        cls.h=[ExperimentResult.from_dict(r) for r in s['results'][:9]]
        cls.meta=s['events'][0]['supplied']['dataset']

    def test_pool_and_blind_request_ignore_all_measurements(self):
        changed=[replace(r,status='error',mean_cv_macro_f1=.999,mean_train_macro_f1=.001,
                         cv_scores={'macro_f1':[.999]*9},confusion_matrices=[[[1,2],[3,4]]]) for r in self.h]
        self.assertEqual(v9.pool(self.h,self.meta),v9.pool(changed,self.meta))
        self.assertEqual(v9.build_request(self.h,self.meta,feedback=False),v9.build_request(changed,self.meta,feedback=False))
        fm,fs,fc=v9.build_request(self.h,self.meta,feedback=True)
        bm,bs,bc=v9.build_request(self.h,self.meta,feedback=False)
        self.assertEqual(fs,bs);self.assertEqual(fm[0],bm[0]);self.assertEqual(fc['actions'],bc['actions'])

    def test_candidates_are_untried_and_unique(self):
        seen={v9.effective_key(r.config,self.meta) for r in self.h}
        for a in v9.pool(self.h,self.meta):
            cfg=decode_config({**a['config'],'dataset':'openml_43','seed':42,'experiment_id':'x'},get_registry())
            k=v9.effective_key(cfg,self.meta);self.assertNotIn(k,seen);seen.add(k)

    def test_successful_witness_is_in_pool_without_its_score(self):
        witness=json.loads(Path('artifacts/action_neighborhood_v2/results.json').read_text())['witnesses'][0]
        cfg=decode_config(witness['candidate'],get_registry());target=v9.effective_key(cfg,self.meta)
        actions=v9.pool(self.h,self.meta)
        self.assertTrue(any(v9.effective_key(decode_config({**a['config'],'dataset':'openml_43','seed':42,'experiment_id':'x'},get_registry()),self.meta)==target for a in actions))
        _,_,ctx=v9.build_request(self.h,self.meta,feedback=False)
        self.assertNotIn(str(witness['candidate_cv']),json.dumps(ctx))

    def response(self):
        _,schema,ctx=v9.build_request(self.h,self.meta,feedback=True);a=v9.pool(self.h,self.meta)[0]
        d={k:'Hypothesis, not an observed result' for k in ('hypothesis','rationale','reflection','expected_outcome','next_plan')}
        d.update(action_id=a['action_id'],observation=v9.v8.observation(self.h,True),basis_ids=[a['reference_id']])
        return d,schema,ctx,a

    def test_compile_and_bind_diff(self):
        d,s,c,a=self.response()
        cfg,_,audit=v9.validate_response(json.dumps(d),s,c,self.h,dataset='openml_43',seed=42,experiment_id='x')
        self.assertEqual(v9.compact_config(cfg),a['config']);self.assertEqual(audit['action'],a)
        self.assertFalse(audit['free_text_verified'])

    def test_unknown_action_rejected(self):
        d,s,c,a=self.response();d['action_id']='invented'
        with self.assertRaises(ValueError):v9.validate_response(json.dumps(d),s,c,self.h,dataset='openml_43',seed=42,experiment_id='x')

    def test_reference_required(self):
        d,s,c,a=self.response();d['basis_ids']=[r.experiment_id for r in self.h if r.experiment_id!=a['reference_id']][:1]
        with self.assertRaisesRegex(ValueError,'reference_id'):v9.validate_response(json.dumps(d),s,c,self.h,dataset='openml_43',seed=42,experiment_id='x')


if __name__=='__main__':unittest.main()
