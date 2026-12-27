"""Consistency checks using just the compact report, without source data or API calls."""
import unittest

from scripts.audit_studio_hypothesis_study import PAIRED, REPORT, compare, read
from scripts.studio_hypothesis_study import BRANCHES, CASES, h


class Report093Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(REPORT)
        cls.paired = read(PAIRED)

    def test_complete_comparison(self):
        runs = self.data['runs']
        self.assertEqual(set(runs), set(CASES))
        self.assertEqual(compare(runs), self.data['comparison'])
        for key, branches in runs.items():
            meta = self.data['protocol']['cases'][key]
            self.assertEqual(set(branches), set(BRANCHES))
            for branch, calls in zip(BRANCHES, (16, 3, 0), strict=True):
                run = branches[branch]
                self.assertEqual(len(run['request_sha256']), calls)
                self.assertAlmostEqual(sum(r['upper_cost_usd'] for r in run.get('usage_by_call', [])), run['charged'])
                self.assertLessEqual(run['charged'], meta['cap'])
                info = run['result']
                self.assertEqual(len(info['cv_trajectory']), 24)
                self.assertEqual(info['winning_trial'], info['cv_trajectory'].index(max(info['cv_trajectory']))+1)
                t = info['test']
                self.assertEqual(t['TP'] + t['FN'], meta['positive_test'])
                self.assertEqual(t['TP'] + t['FP'] + t['TN'] + t['FN'], meta['test_rows'])
                wrong = t['FP'] + t['FN']
                score = sum(t[k]/(2*t[k]+wrong) for k in ('TP','TN'))
                self.assertAlmostEqual(t['macro_f1'], score)
            paired = self.paired['cases'][key]
            self.assertEqual(paired['test_rows'], meta['test_rows'])
            for branch, match in paired['compared_with'].items():
                new = branches[h.VERSION]['result']['test']
                old = branches[branch]['result']['test']
                self.assertEqual(match['corrected'] - match['introduced'],
                                 old['FN'] + old['FP'] - new['FN'] - new['FP'])

    def test_hypothesis_verdicts(self):
        for branches in self.data['runs'].values():
            seq = branches[h.VERSION]
            self.assertEqual(len(seq['checks']), 16)
            for trial, d in enumerate(seq['checks'], 9):
                self.assertEqual(d['trial'], trial)
                o = d['outcome']
                k = d['plan']['signal']
                delta = o['after'][k] - o['before'][k]
                self.assertAlmostEqual(delta, o['delta'])
                self.assertEqual(o['status'], 'met' if delta>0 else 'missed' if delta<0 else 'tied')
                values = seq['result']['cv_trajectory']
                self.assertEqual(o['new_leader'], values[trial-1] > max(values[:trial-1]))
