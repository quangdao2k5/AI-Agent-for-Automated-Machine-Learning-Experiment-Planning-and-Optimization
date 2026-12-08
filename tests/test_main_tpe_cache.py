from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from scripts import main_benchmark as b
from scripts.main_benchmark_tpe_cached import CachedTPEAgent


class CachedTPETests(unittest.TestCase):
    def test_cached_feedback_resume_and_unique_ml_budget(self):
        bundle=b.runtime.load_case('case_1063_137_maximize')
        old=b.read_rows(b.BASE/'sessions'/'case_1063_137_maximize'/'optuna_tpe'/'results.jsonl')
        known={b.ExperimentResult.from_dict(r).config.signature():b.ExperimentResult.from_dict(r) for r in old}
        def executor(c,*args,**kwargs):
            return replace(known.get(c.signature(),bundle.baseline),config=c,experiment_id=c.experiment_id)
        config={**b.read(b.PLAN)['execution'],'max_proposal_attempts':100}
        with TemporaryDirectory() as td,patch.object(b.runner,'make_agent',lambda bundle,client:CachedTPEAgent(bundle)):
            full=Path(td)/'full';resumed=Path(td)/'resumed';client=SimpleNamespace(method='optuna_tpe')
            b.runner.run_case(bundle,client,full,config,executor=executor)
            b.runner.run_case(bundle,client,resumed,config,pause_after_slots=12,executor=executor)
            b.runner.run_case(bundle,client,resumed,config,resume=True,executor=executor)
            a=[b.ExperimentResult.from_dict(r) for r in b.read_rows(full/'results.jsonl')]
            c=[b.ExperimentResult.from_dict(r) for r in b.read_rows(resumed/'results.jsonl')]
            self.assertEqual(len(a),24)
            self.assertEqual([r.config.signature() for r in a],[r.config.signature() for r in c])
            self.assertEqual(len({r.config.signature() for r in a}),24)
            events=b.read(resumed/'local_journal.json');hits=[e for e in events if e['status']=='cached_duplicate']
            self.assertTrue(hits)
            for e in hits:
                prior={r.experiment_id:r for r in c[:e['turn']]}
                self.assertIn(e['cached_from'],prior)
                self.assertEqual(e['cached_cv'],prior[e['cached_from']].mean_cv_macro_f1)
            replay=CachedTPEAgent(bundle);replay.on_session_resume(resumed,c)
            self.assertEqual(len(replay.inner._study.trials),len(events))


if __name__=='__main__':unittest.main()
