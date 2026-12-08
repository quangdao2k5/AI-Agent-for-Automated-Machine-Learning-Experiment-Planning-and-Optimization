import copy
import unittest
from pathlib import Path
from scripts.run_quality_study import freeze
from scripts.quality_study_v1.repeated import RepeatedExecutor, BASE
from scripts.matched_v1.data import bundle
from scripts.grounded_suite import read
from scripts.evaluate_quality_study import audit_search

class QualityStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract=freeze()

    def test_primary_folds_follow_each_case_seed(self):
        cases={c['seed']:c for c in self.contract['cases'] if c['data_id']==43}
        for seed in (42,137,2026):
            executor=RepeatedExecutor(cases[seed],bundle(43,seed))
            self.assertEqual(executor.foldsets['primary'],cases[seed]['split']['cv_folds'])
            self.assertEqual(len(executor.foldsets),3)
        self.assertNotEqual(cases[42]['split'],cases[137]['split'])

    def test_replay_rejects_modified_prompt(self):
        s=next(s for s in self.contract['sessions'] if s['id']=='openml_43_seed_42/with_feedback/repeat_1')
        case=next(c for c in self.contract['cases'] if c['case_id']==s['case_id'])
        state=read(BASE/'sessions'/s['id']/'state.json')
        self.assertTrue(audit_search(s,case,state,self.contract)['passed'])
        bad=copy.deepcopy(state);bad['events'][0]['messages'][0]['content']+=' modified'
        with self.assertRaisesRegex(ValueError,'Context replay differs'):
            audit_search(s,case,bad,self.contract)

    def test_replay_rejects_modified_score(self):
        s=next(s for s in self.contract['sessions'] if s['id']=='openml_43_seed_42/without_feedback/repeat_1')
        case=next(c for c in self.contract['cases'] if c['case_id']==s['case_id'])
        state=read(BASE/'sessions'/s['id']/'state.json');state['results'][1]['mean_cv_macro_f1']+=.01
        with self.assertRaisesRegex(ValueError,'Nine-fold aggregate differs'):
            audit_search(s,case,state,self.contract)

if __name__=='__main__':unittest.main()
