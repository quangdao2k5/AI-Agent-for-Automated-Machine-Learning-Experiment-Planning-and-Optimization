from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from scripts import studio_web as web, study_studio_cutoff as cutoff
from scripts.selection_v2 import client
from scripts.studio_diagnostics import fixed_errors
from src.proposer import ProposerBudgetExhausted, ProposerFatalError


class StudioDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.anchor = dict(cutoff=.3, repeats=[dict(TP=7, FN=3, FP=1, TN=9)] * 3)
        self.tuned = dict(cutoff=.7, repeats=[dict(TP=3, FN=7, FP=0, TN=10)] * 3)
        self.outcome = dict(fixed_cutoff=.3, paired=[0,0,0],
                            before=dict(recall=.7, accuracy=.8), after=dict(recall=.9, accuracy=.85))

    def test_uses_paired_cutoff_even_when_the_reported_child_has_retuned(self):
        errors = fixed_errors(self.anchor, self.tuned, self.outcome)
        self.assertEqual(errors, dict(repeats=3, before=dict(FP=1, FN=3), after=dict(FP=2, FN=1)))
        self.assertIsNone(fixed_errors(self.anchor, dict(self.tuned, cutoff=.3), self.outcome))

    def test_omits_ambiguous_counts_and_partial_results(self):
        for case in [None, {}, dict(self.outcome, paired=[0]), dict(self.outcome, fixed_cutoff=.2),
                     dict(self.outcome, after=dict(accuracy=.8001, recall=.7)),
                     dict(self.outcome, after=dict(accuracy=1, recall=.4)),
                     dict(self.outcome, before=dict(accuracy=.9, recall=.9)),
                     dict(self.outcome, after=dict(accuracy=.8, recall=float('nan')))]:
            self.assertIsNone(fixed_errors(self.anchor, self.tuned, case))
        invalid = deepcopy(self.anchor)
        invalid['repeats'][0] = dict(TP=8, FN=3, FP=1, TN=9)
        self.assertIsNone(fixed_errors(invalid, self.tuned, self.outcome))

    def test_demo_projection_preserves_plans_and_records(self):
        path = web.ASSETS/'demo-steps.json'
        raw = path.read_bytes()
        projected = web.read(path)
        self.assertEqual(raw, path.read_bytes())
        for d, original in zip(projected['decisions'], json.loads(raw)['decisions'], strict=True):
            self.assertIn('error_check', d)
            self.assertEqual(d['outcome'], original['outcome'])
            self.assertEqual(d['plan'], original['plan'])
        e = projected['decisions'][18-9]['error_check']
        self.assertEqual(e['before'], dict(FP=404/3, FN=226/3))
        self.assertEqual(e['after'], dict(FP=392/3, FN=227/3))

    def test_web_sends_only_one_request_and_obeys_cap(self):
        with TemporaryDirectory() as tmp, patch.object(web.studio_engine, 'POLICY', web.studio_engine.POLICY), \
                patch.dict('os.environ', OPENAI_API_KEY='offline', OPENAI_BASE_URL='http://127.0.0.1:1/v1'), \
                patch.object(web, 'quote', return_value=dict(reserved_usd=.002)):
            web.configure_live_model()
            folder = Path(tmp)
            ledger = folder/'ledger.jsonl'
            ledger.write_text(json.dumps(dict(session=folder.name, status='response',
                                              upper_cost_usd=.0345, cost_usd=.0145))+'\n')
            for cap, limit in [(.0365, 1200), (.036, 600)]:
                state = dict(cap=cap)
                with patch.object(client.RequestBudgetClient, 'chat', autospec=True,
                                  return_value=SimpleNamespace(text='{}')) as call:
                    self.assertEqual(web.web_plan(folder, state, [], {}), {})
                    call.assert_called_once()
                    self.assertEqual(call.call_args.args[0].max_tokens, limit)
                    self.assertEqual(state['charged'], .0345)
            # Use the real admission function for an insufficient remaining balance.
            with patch.object(client, 'quote', return_value=dict(reserved_usd=.001)):
                with self.assertRaises(ProposerBudgetExhausted):
                    web.web_plan(folder, dict(cap=.035), [], {})
                ledger.write_text(json.dumps(dict(session=folder.name, status='unknown', reserved_usd=.003)))
                with self.assertRaises(ProposerFatalError):
                    web.web_plan(folder, dict(cap=.036), [], {})
                self.assertEqual(len(web.read_rows(ledger)), 1)

    def test_cutoff_needs_two_improving_repeats_and_no_loss(self):
        labels = np.array([0, 1])
        wins, loss, flat = [.2,.47], [.48,.6], [.2,.6]
        for rows in [[wins, flat, flat], [wins,wins,loss]]:
            self.assertEqual(cutoff.choose(labels, np.array(rows), .5)['selected'], .5)
        self.assertEqual(cutoff.choose(labels, np.array([wins,wins,flat]), .5)['selected'], .47)

    def test_report_matches_locked_choices_and_held_out_counts(self):
        report = cutoff.read(cutoff.DEST)
        before = cutoff.read(cutoff.EVIDENCE/'096-cutoff-lock.json')
        self.assertEqual(before['method'], sha256(Path(cutoff.__file__).read_bytes()).hexdigest())
        for group, count in [('current', 4), ('archive', 36)]:
            self.assertEqual(len(report[group]), count)
            self.assertEqual(before[group].keys(), report[group].keys())
            for k, record in report[group].items():
                self.assertEqual(before[group][k], {key:record[key] for key in before[group][k]})
                self.assertEqual(record['delta'], record['revised_test']['macro_f1']-record['original_test']['macro_f1'])
            self.assertEqual(cutoff.stats(report[group].values()), report[group+'_stats'])
        self.assertEqual(report['current_stats']['changed'], 0)
        self.assertFalse(report['passed'])

    def test_paired_audit_matches_the_frozen_traces(self):
        audit = cutoff.read(cutoff.EVIDENCE/'096-error-audit.json')
        old = cutoff.read(cutoff.EVIDENCE/'093-three-datasets.json')['runs']
        old['phoneme'] = cutoff.read(cutoff.EVIDENCE/'092-phoneme.json')['runs']
        self.assertEqual(set(audit), set(old))
        for name, run in audit.items():
            checks = old[name]['hypothesis-v1']['checks']
            self.assertEqual(len(checks), 16)
            for check, row in zip(checks, run['measurements'], strict=True):
                self.assertEqual((check['parent'], check['trial']), (row['parent'], row['trial']))
                self.assertEqual(check['outcome']['fixed_cutoff'], row['fixed'])
                self.assertEqual(check['outcome']['primary_delta'], row['primary_delta'])
                errors = row['errors']
                self.assertEqual(row['increased'], [k for k in ('FP','FN')
                                                    if errors['after'][k] > errors['before'][k]])
            self.assertEqual(run['gains_with_more_errors'], [row['trial'] for row in run['measurements']
                             if row['increased'] and row['primary_delta'] > 0])
