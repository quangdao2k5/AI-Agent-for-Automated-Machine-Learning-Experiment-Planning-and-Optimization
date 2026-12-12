import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from sklearn.datasets import load_iris
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

from scripts import studio_engine, studio_web
from src.proposer import ProposerBudgetExhausted
from scripts.studio_engine import METRICS, POLICY, choose_point, goal, group_key, metrics, parse_csv, prepare


class WebObjectives(unittest.TestCase):
    def test_upload_rejects_shifted_or_incomplete_records(self):
        for raw, message in [(b'x,y\n10,2,0\n20,4,1\n', 'Dòng 2'),
                             (b'x,y\n10,0\n20\n', 'Dòng 3'),
                             (b'x,y\n\xff,0', 'UTF-8')]:
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, message):
                studio_web.upload_frame(raw)

    def test_upload_reports_feature_issues_and_keeps_all_label_candidates(self):
        raw = ('\ufeffname,flag,x,target,empty,inf\r\n"first, sample",1,4,yes,?,0\r\n'
               '"second\nsample",0,,no,NA,inf\r\n"third",1,9,no,,1\r\n').encode()
        frame = studio_web.upload_frame(raw)
        info = studio_web.upload_info(frame)
        self.assertEqual(frame['name'].tolist(), ['first, sample', 'second\nsample', 'third'])
        self.assertEqual(info['binary'], {'flag': ['1','0'], 'target':['yes','no']})
        self.assertEqual(set(info['feature_issues']), {'name','target','empty','inf'})

    def test_metric_definitions(self):
        y = np.array([1, 0, 1, 1, 0, 0, 0])
        p = np.array([.9, .2, .4, .1, .1, .6, .8])
        for cutoff in (.2, .5, 1.):
            observed = metrics(y, p, cutoff)
            predicted = p >= cutoff
            expected = (f1_score(y, predicted, average='macro'), recall_score(y, predicted),
                        precision_score(y, predicted, zero_division=0), accuracy_score(y, predicted))
            for key, value in zip(METRICS, expected):
                self.assertAlmostEqual(observed[key], value)

    def test_primary_metric_changes_winner_and_gate_takes_precedence(self):
        a = {'cutoff': .25, 'values': dict(recall=.99, precision=.52)}
        b = {'cutoff': .50, 'values': dict(recall=.87, precision=.88)}
        for primary, side, expected in [('recall', None, a), ('precision', None, b), ('recall', 'precision', b)]:
            objective = goal(dict(mode='maximize',metric=primary,secondary=side,minimum=.8))
            self.assertEqual(choose_point([a, b], objective), expected)

    def test_six_groups_reused_for_every_metric(self):
        for metric in METRICS:
            groups = {group_key(profile,goal(dict(metric=metric,mode=mode,target=target)),.5)
                      for mode,target in [('maximize',None),('target',.501),('target',1.)]
                      for profile in ('numeric','structured')}
            self.assertEqual(groups,set(POLICY['groups']))
            # At a perfect baseline there is no remaining primary metric gap.
            self.assertEqual(group_key('numeric', goal(dict(metric=metric,mode='target',target=1)),1.),
                             'target_lower_gap__numeric')

    def test_bad_columns_and_targets(self):
        with self.assertRaises(ValueError):
            parse_csv(b'x,x\n0,1\n')
        with self.assertRaises(ValueError):
            goal(dict(metric='recall', mode='target', target=1.5))
        with self.assertRaises(ValueError):
            prepare(parse_csv(b'x,label\n2,a\n3,b\n'),dict(metric='accuracy',mode='maximize', label='label',positive='c'))


class StudioSessionStatus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = load_iris(as_frame=True).frame.query('target > 0')
        cls.frame = parse_csv(data.to_csv(index=False).encode())

    def run_session(self, mode, advisor, target=None):
        options = dict(label='target', positive='2', metric='accuracy', mode=mode, target=target)
        prepared = prepare(self.frame, options)
        points = [dict(cutoff=.5, values=dict.fromkeys(METRICS, .8), repeats=[])]
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)
        state = dict(status='running', trials=[], decisions=[], goal=prepared[-1])
        with patch.object(studio_engine, 'advise', side_effect=advisor), \
                patch.object(studio_engine, 'curve', return_value=points):
            studio_engine.optimize(prepared, folder, state)
        return studio_web.read(folder/'state.json')

    def test_partial_and_budget_stops_keep_result(self):
        for exception, status in [(RuntimeError('offline fixture'), 'error'),
                                  (ProposerBudgetExhausted('case_usd_limit'), 'budget_exhausted')]:
            with self.subTest(status=status):
                s = self.run_session('maximize', exception)
                self.assertEqual((s['status'], len(s['trials'])), (status, 8))
                self.assertIn('accuracy', s['test'])
                self.assertEqual(s['activity'], s['stop'])

    def test_normal_endings_and_decision_evidence(self):
        def advisor(folder, state, messages, schema, feedback):
            from scripts.check_studio_http import fixture_response
            return json.loads(fixture_response(None, messages, response_schema=schema).text)
        for mode, target, code, length in [('target', .75, 'target_met', 1), ('target', .95, 'target_unmet', 24),
                                           ('maximize', None, 'search_complete', 24)]:
            with self.subTest(code=code):
                s = self.run_session(mode, advisor, target)
                self.assertEqual((s['status'], s['stop_code'], len(s['trials'])), ('done', code, length))
                self.assertEqual(len(s['decisions']), 3 if length == 24 else 0)
                for d in s['decisions']:
                    self.assertIn(d['plan']['choice'], d['choices'])
                    self.assertEqual(d['evidence'], d['measurements'][d['plan']['evidence']])

    def test_historical_status_is_projected_without_rewriting_files(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'state.json'
            for reason, status in [('Dừng trước lần gọi vượt trần API.', 'budget_exhausted'),
                                   ('Dừng khi đánh giá abc: lỗi.', 'error'), ('Dừng gọi GPT (ValueError).', 'error'),
                                   ('Hoàn tất lượt tìm kiếm.', 'done')]:
                original = json.dumps(dict(status='done', stop=reason, activity='Đã hoàn tất'))
                path.write_text(original)
                self.assertEqual(studio_web.read(path)['status'], status)
                self.assertEqual(path.read_text(), original)
