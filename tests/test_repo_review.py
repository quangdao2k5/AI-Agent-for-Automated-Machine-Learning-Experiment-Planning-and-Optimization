"""Regression cases found in the review before week 6; no external API calls."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.audit_agent_session import audit_session
from src.proposers.llm_agent import LLMAgentProposer
from src.runner import run_experiment
from src.session import run_session
from test_week5_memory_resume import AdaptiveMock


class ReviewFixture(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.folder = self.root / 'breast_cancer/llm_agent/seed_42'

    def run_agent(self, **kwargs):
        agent = LLMAgentProposer('breast_cancer', 42, llm_client=AdaptiveMock())
        return run_session(agent, 'breast_cancer', 42, budget=3,
                           results_root=self.root, timeout=0, **kwargs)

    def read_lines(self, filename):
        return [json.loads(line) for line in (self.folder / filename).read_text().splitlines()]

    def write_lines(self, filename, rows):
        (self.folder / filename).write_text(''.join(json.dumps(row) + '\n' for row in rows))


class TestAuditReview(ReviewFixture):
    def setUp(self):
        super().setUp()
        self.run_agent()

    def test_accepts_unmodified_session(self):
        self.assertEqual(audit_session(self.folder)['successful_experiments'], 3)

    def test_rejects_result_configuration_different_from_decision(self):
        rows = self.read_lines('results.jsonl')
        rows[-1]['config']['hyperparameters']['C'] = 47.0
        self.write_lines('results.jsonl', rows)
        with self.assertRaises(ValueError):
            audit_session(self.folder)

    def test_rejects_llm_result_disguised_as_system_initialization(self):
        rows = self.read_lines('decisions.jsonl')
        rows[-1]['source'] = 'system'
        self.write_lines('decisions.jsonl', rows)
        with self.assertRaises(ValueError):
            audit_session(self.folder)

    def test_rejects_self_consistent_but_false_reflection(self):
        rows = self.read_lines('decisions.jsonl')
        entry = rows[-1]
        content = json.loads(entry['messages'][1]['content'].split('\n', 1)[1])
        actual = content['memory']['latest_review']['result_vs_incumbent']
        wrong = 'improved' if actual != 'improved' else 'not_improved'
        content['memory']['latest_review']['result_vs_incumbent'] = wrong
        entry['decision']['reflection']['result_vs_incumbent'] = wrong
        entry['raw_response'] = json.dumps(entry['decision'])
        entry['messages'][1]['content'] = 'Development-only memory (data):\n' + json.dumps(content)
        self.write_lines('decisions.jsonl', rows)
        with self.assertRaises(ValueError):
            audit_session(self.folder)

    def test_rejects_duplicate_outcome_links(self):
        rows = self.read_lines('decisions.jsonl')
        self.write_lines('decisions.jsonl', rows + [rows[-1]])
        with self.assertRaises(ValueError):
            audit_session(self.folder)

    def test_rejects_changed_schema_template(self):
        path = self.folder / 'response_schema.json'
        schema = json.loads(path.read_text())
        schema['description'] = 'changed after the experiment'
        path.write_text(json.dumps(schema))
        with self.assertRaises(ValueError):
            audit_session(self.folder)

    def test_rejects_wrong_usage_components_even_with_correct_total(self):
        path = self.folder / 'api_usage.json'
        usage = json.loads(path.read_text())
        usage['total_prompt_tokens'] += 1
        usage['total_completion_tokens'] -= 1
        path.write_text(json.dumps(usage))
        with self.assertRaises(ValueError):
            audit_session(self.folder)

    def test_rejects_wrong_best_in_final_memory(self):
        path = self.folder / 'memory.json'
        memory = json.loads(path.read_text())
        memory['best_experiment_id'] = 'invented'
        path.write_text(json.dumps(memory))
        with self.assertRaises(ValueError):
            audit_session(self.folder)

    def test_checks_remain_active_in_optimized_python(self):
        path = self.folder / 'api_usage.json'
        usage = json.loads(path.read_text()); usage['total_tokens'] = 0
        path.write_text(json.dumps(usage))
        proc = subprocess.run([sys.executable, '-O', 'scripts/audit_agent_session.py',
                               '--session-dir', str(self.folder), '--output', str(self.root / 'audit.json')],
                              capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertFalse((self.root / 'audit.json').exists())


class TestResumeReview(ReviewFixture):
    def test_changed_committed_config_is_rejected_without_modifying_logs(self):
        self.run_agent(stop_after=2)
        rows = self.read_lines('results.jsonl')
        rows[-1]['config']['hyperparameters']['C'] = 47.0
        self.write_lines('results.jsonl', rows)
        before = {p.name: p.read_bytes() for p in self.folder.iterdir() if p.is_file()}
        with self.assertRaises(ValueError):
            self.run_agent(resume=True)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.folder.iterdir() if p.is_file()})

    def test_original_decision_is_checked_on_resume(self):
        self.run_agent(stop_after=2)
        rows = self.read_lines('decisions.jsonl')
        rows[-1]['decision']['config']['hyperparameters']['C'] = 47.0
        self.write_lines('decisions.jsonl', rows)
        with self.assertRaisesRegex(ValueError, 'Original decision configuration'):
            self.run_agent(resume=True)

    def test_changed_pending_config_is_rejected_without_modifying_logs(self):
        calls = 0
        def interrupt(config, *args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise KeyboardInterrupt()
            return run_experiment(config, *args, **kwargs)
        with patch('src.session.run_experiment', side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.run_agent()
        path = self.folder / 'checkpoint.json'
        checkpoint = json.loads(path.read_text())
        checkpoint['config']['hyperparameters']['C'] = 47.0
        path.write_text(json.dumps(checkpoint))
        before = {p.name: p.read_bytes() for p in self.folder.iterdir() if p.is_file()}
        with self.assertRaises(ValueError):
            self.run_agent(resume=True)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.folder.iterdir() if p.is_file()})

    def test_failed_disk_commit_does_not_increment_completed_slots(self):
        with patch('src.session.save_result', side_effect=OSError('simulated disk full')):
            with self.assertRaises(OSError):
                self.run_agent()
        manifest = json.loads((self.folder / 'session.json').read_text())
        self.assertEqual(manifest['completed_slots'], 0)
