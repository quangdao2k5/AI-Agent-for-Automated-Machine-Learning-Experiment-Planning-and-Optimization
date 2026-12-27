import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from sklearn.datasets import load_iris

from scripts import studio_engine as engine, studio_hypothesis as h, studio_web
from scripts.check_studio_hypothesis import checks, summary


class StudioHypothesisTests(unittest.TestCase):
    def setUp(self):
        self.goal = engine.goal(dict(mode='maximize', metric='macro_f1'))
        self.meta = dict(n_features=5, missing_values={})
        self.anchor = next(a for a in engine.base.catalogue('upload', 42, self.meta)
                           if a['family'] == 'extra_trees')
        self.anchor.update(cutoff=.55, values=dict(macro_f1=.8),
                           repeats=[dict(macro_f1=.8, FP=2, FN=2)] * 3)

    def test_single_edit_semantic_deduplication(self):
        moves = h.menu([self.anchor], self.goal, self.meta, 100)
        self.assertEqual([m['new'] for m in moves.values() if m['parameter']=='max_features'], [1.0])
        seen = set()
        for m in moves.values():
            original, child = self.anchor['config'], m['action']['config']
            self.assertEqual(original['preprocessing'], child['preprocessing'])
            self.assertEqual(original['model_id'], child['model_id'])
            def params(c):
                return dict(**c['hyperparameters'], class_weight=c['class_weight'])
            old, new = params(original), params(child)
            self.assertEqual([key for key in old if old[key]!=new[key]], [m['parameter']])
            self.assertEqual((m['old'], m['new']), (old[m['parameter']], new[m['parameter']]))
            identity = h.effective_key(h.decode_config(child, h.get_registry()), self.meta)
            self.assertNotIn(identity, seen)
            seen.add(identity)

    def test_plan_must_use_menu_and_previous_measurement(self):
        moves = h.menu([self.anchor], self.goal, self.meta, 100)
        self.anchor['test'] = 'secret'
        history = [dict(family='extra_trees', parameter='max_depth', new=10, signal='macro_f1',
                        outcome=dict(status='missed', primary_delta=-.02))]
        msg, schema = h.request([self.anchor], history, self.goal, moves, 5)
        self.assertNotIn('secret', msg[-1]['content'])
        self.assertEqual(json.loads(msg[-1]['content'])['previous_check'], history[0]['outcome'])
        plan = dict(move='m1', signal='precision', previous_result='missed', update='abc', mechanism='xyz')
        h.check_response(plan, schema)
        for bad in [dict(previous_result='met'), dict(move='m9999'), dict(signal='test'), dict(update=' '),
                    dict(mechanism=None), dict(extra='not allowed')]:
            with self.assertRaises(ValueError):
                h.check_response({**plan, **bad}, schema)

    def test_tuned_gain_cannot_validate_a_fixed_cutoff_prediction(self):
        fixed = dict(cutoff=.55, values=dict(macro_f1=.75), repeats=[dict(macro_f1=.75)]*3)
        tuned = dict(cutoff=.6, values=dict(macro_f1=.85))
        result = h.compare(self.anchor, tuned, [tuned, fixed], 'macro_f1', self.goal)
        self.assertEqual(result['status'], 'missed')
        self.assertAlmostEqual(result['delta'], -.05)
        self.assertAlmostEqual(result['tuned_delta'], .05)
        self.assertTrue(all(x<0 for x in result['paired']))

    def test_display_warnings(self):
        event = dict(parameter='max_depth', old=None, new=20,
                     plan=dict(update='Giảm max_depth tăng bias.', mechanism='Thử tăng độ sâu.'))
        self.assertEqual(set(h.text_warnings(event)), {'mechanism'})
        event.update(parameter='max_features', new=1., old='sqrt',
                     plan=dict(update='macro_f1, L2, log2, max_features=1.0', mechanism='Recall 99%'))
        self.assertEqual(set(h.text_warnings(event)), {'mechanism'})

    def test_only_the_recorded_setting_is_exempt_from_numeric_checks(self):
        event = dict(parameter='max_features', old='sqrt', new=1.0,
                     plan=dict(update='Bỏ max_features log2. Thử max_features 1.0.',
                               mechanism='Đổi max_features 1.0 để xét thêm đặc trưng.'))
        for form in ('max_features 1.0', 'max_features=1.0', 'max_features = 1,0'):
            with self.subTest(form=form):
                event['plan']['mechanism'] = f'Thử {form}.'
                self.assertEqual(studio_web.display_warnings(event), {})
        for claim in ('max_features 1.01', 'max_features 1.0%', 'max_features 0.5',
                      'gamma 1.0', 'Macro-F1 1.0', 'max_features 1.0, Recall tăng 4%'):
            with self.subTest(claim=claim):
                event['plan']['mechanism'] = claim
                self.assertEqual(studio_web.display_warnings(event), {'mechanism': 'unverified_number'})
        event.update(parameter='max_depth', old=None, new=10,
                     plan=dict(update='Giới hạn max_depth 10.', mechanism='Tăng max_depth 10.'))
        self.assertIn('sai chiều', studio_web.display_warnings(event)['mechanism'])

    def test_demo_preserves_verified_results_and_flags_inverted_direction(self):
        path = studio_web.ASSETS/'demo-steps.json'
        before = path.read_bytes()
        state = studio_web.read(path)
        study = json.loads((engine.ROOT/'reports/evidence/093-three-datasets.json').read_text())
        run = study['runs']['bankruptcy'][h.VERSION]
        self.assertEqual(summary(state), run['result'])
        self.assertEqual(checks(state), run['checks'])
        self.assertEqual(state['id'], 'demo-steps')
        self.assertEqual(state['export'], 'unavailable')
        self.assertEqual((state['charged'], state['calls']), (run['charged'], 16))
        for i, event in enumerate(state['decisions'], 8):
            ctx = event['context']
            self.assertEqual(ctx['through'], i)
            self.assertEqual(ctx['menu'][event['plan']['move']],
                             [event['parent'], event['parameter'], event['new']])
            parent = next(t for t in state['trials'][:i] if t['id'] == event['parent'])
            def value(t):
                cfg = t['config']
                return dict(**cfg['hyperparameters'], class_weight=cfg['class_weight'])[event['parameter']]
            self.assertEqual((value(parent), value(state['trials'][i])), (event['old'], event['new']))
        self.assertIn('nhầm chiều', state['decisions'][19-9]['warnings']['mechanism'])
        self.assertIn('Giảm max_iter', state['decisions'][19-9]['plan']['mechanism'])
        self.assertNotIn('mechanism', state['decisions'][18-9]['warnings'])
        self.assertEqual(path.read_bytes(), before)

    def test_warning_distinguishes_error_reduction_from_parameter_reduction(self):
        event = dict(parameter='max_iter', old=100, new=200,
                     plan=dict(update='Tăng max_iter để giảm sai số.', mechanism='Giảm max_iter.'))
        self.assertEqual(set(studio_web.display_warnings(event)), {'mechanism'})
        event.update(old=200, new=100)
        self.assertEqual(set(studio_web.display_warnings(event)), {'update'})

    def test_early_target_and_budget_stop(self):
        frame = studio_web.upload_frame(load_iris(as_frame=True).frame.query('target > 0').to_csv(index=False).encode())
        for mode, code, count in [('target','target_met',1), ('maximize','budget_exhausted',8)]:
            prepared = engine.prepare(frame, dict(label='target', positive='2', metric='accuracy', mode=mode, target=.8))
            state = dict(trials=[], decisions=[])
            planner = Mock(side_effect=h.ProposerBudgetExhausted('case_usd_limit'))
            with TemporaryDirectory() as tmp, patch.object(engine, 'curve', return_value=[
                    dict(cutoff=.5, values=dict(accuracy=.9), repeats=[dict(accuracy=.9, FP=1, FN=2)]*3)]):
                h.optimize(prepared, Path(tmp), state, planner=planner)
            self.assertEqual(state['stop_code'], code)
            self.assertEqual(len(state['trials']), count)
            self.assertEqual(planner.call_count, int(mode=='maximize'))
            self.assertEqual(state['decisions'], [])


if __name__ == '__main__':
    unittest.main()
