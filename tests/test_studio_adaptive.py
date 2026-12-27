import json
from hashlib import sha256
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from sklearn.datasets import load_iris
from scripts import studio_adaptive as adaptive, studio_web as web
from scripts.study_studio_adaptive import OLD, REPORT, compare, fallback
from src.proposer import ProposerBudgetExhausted


class AdaptiveTest(unittest.TestCase):
    def test_saved_comparison_keeps_rule_substitutions_out_of_gpt_counts(self):
        record = json.loads(REPORT.read_text())
        lock = record['protocol']
        self.assertEqual(sha256(OLD.read_bytes()).hexdigest(), lock['reference'])
        self.assertEqual(sha256(Path(adaptive.__file__).read_bytes()).hexdigest(), lock['method'])
        self.assertEqual(record['comparison'], compare(record['runs']))
        self.assertFalse(record['comparison']['passed'])
        replaced = []
        for name, case in record['runs'].items():
            self.assertEqual(len(case['requests']), 16)
            self.assertEqual(case['result']['trial_count'], 24)
            self.assertLessEqual(case['charged'], case['cap'])
            self.assertAlmostEqual(sum(row['cost'] for row in case['requests']), case['charged'])
            for receipt, step in zip(case['requests'], case['decisions'], strict=True):
                self.assertIn(receipt['finish'], ('length', 'stop'))
                self.assertEqual(step['source'], 'gpt' if receipt['finish']=='stop' else 'rule')
                if step['source'] == 'rule':
                    replaced.append((name, step['after']+1))
        self.assertCountEqual(replaced, [('pumpkin',14),('pc4',11)])

    def test_break_streak_only_after_three_losses_and_only_if_possible(self):
        a = dict(action=dict(family='a'))
        b = dict(action=dict(family='b'))
        moves = dict(a=a, b=b)
        loss = dict(family='a', outcome=dict(new_leader=False))
        win = dict(family='a', outcome=dict(new_leader=True))
        other = dict(family='b', outcome=dict(new_leader=False))
        for events in ([], [loss]*2, [loss, win, loss], [loss, other, loss]):
            self.assertEqual(adaptive.shortlist(moves, events), (moves, None))
        self.assertEqual(adaptive.shortlist(moves, [loss]*3), (dict(b=b), 'a'))
        self.assertEqual(adaptive.shortlist(dict(a=a), [loss]*3), (dict(a=a), None))

    def test_error_prediction_uses_original_cutoff(self):
        def point(cut, fp, fn):
            return dict(cutoff=cut, repeats=[dict(FP=fp, FN=fn)]*3)
        parent = point(.2, 5, 6)
        points = [point(.5, 1, 9), point(.2, 8, 4)]
        fp = adaptive.evaluate_errors(parent, points, 'FP')
        fn = adaptive.evaluate_errors(parent, points, 'FN')
        self.assertEqual(fp['status'], 'missed')
        self.assertEqual(fn['status'], 'met')
        self.assertEqual(fn['after'], dict(FP=8, FN=4))
        self.assertEqual(adaptive.evaluate_errors(parent, [parent], 'FP')['status'], 'tied')

    def test_offline_decision_and_stop_paths(self):
        frame = web.upload_frame(load_iris(as_frame=True).frame.query('target > 0').to_csv(index=False).encode())
        prepared = adaptive.engine.prepare(frame, dict(mode='maximize', metric='recall', secondary='precision',
                                                       minimum=.8, label='target', positive='2'))
        def point(action, *args):
            return [dict(cutoff=.5, repeats=[dict(FP=1,FN=2,recall=.8)]*3,
                         values=dict(recall=.8,precision=.9,macro_f1=.85,accuracy=.9))]
        for stop, n in [('budget_exhausted', 9), ('proposal_error', 9), ('search_complete', 24)]:
            s = dict(decisions=[], trials=[])
            def planner(folder, state, messages, schema):
                ctx = json.loads(messages[-1]['content'])
                self.assertNotIn('test', ctx)
                self.assertNotIn('test', state)
                self.assertEqual(ctx['through'], len(s['trials']))
                self.assertEqual(len(ctx['history']), len(s['decisions']))
                self.assertEqual(set(schema['properties']['move']['enum']), set(ctx['menu']))
                candidate = fallback(messages)
                if ctx['through']>8:
                    self.assertEqual(ctx['observations']['last_edit']['error_check'],s['decisions'][-1]['outcome']['errors'])
                    if stop=='budget_exhausted':
                        raise ProposerBudgetExhausted('case_usd_limit')
                    if stop=='proposal_error':
                        candidate.update(move='invalid')
                return candidate
            with TemporaryDirectory() as tmp, patch.object(adaptive.engine, 'curve', side_effect=point):
                adaptive.optimize(prepared,Path(tmp),s,planner=planner)
            self.assertEqual(s['stop_code'],stop)
            self.assertEqual(len(s['trials']),n)
            self.assertEqual(len(s['decisions']),n-8)
            self.assertTrue(s['feasible'])
            self.assertIn('test', s)
