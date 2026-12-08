import unittest

import numpy as np
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

from scripts.studio_engine import METRICS, POLICY, choose_point, goal, group_key, metrics, parse_csv, prepare


class WebObjectives(unittest.TestCase):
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
