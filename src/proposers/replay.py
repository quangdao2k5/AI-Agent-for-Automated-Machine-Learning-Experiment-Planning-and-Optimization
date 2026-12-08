"""Journal and deterministic replay for local proposers, including Optuna's RNG."""
import json
from dataclasses import replace
from pathlib import Path

from src.llm.integrity import decode_config, require
from src.proposer import Proposer
from src.storage import write_json_atomic
from src.validator import normalize_config


class ReplayProposer(Proposer):
    """Reconstruct ask/tell/reject in order, without repeating any committed fit.

    Own journals are JSON, not executable pickle. Restore uses the exact source,
    dependencies and seed contract enforced by run_session.
    """
    def __init__(self, inner):
        super().__init__(inner.dataset, inner.seed, inner.registry)
        self.inner, self.events, self.folder, self.pending = inner, [], None, None

    @property
    def name(self):
        return self.inner.name

    def session_metadata(self):
        return {**self.inner.session_metadata(), 'resume_journal_version': 1}

    def _flush(self):
        if self.folder:
            write_json_atomic(self.folder / 'proposals.json', {'events': self.events})

    def on_session_start(self, session_dir):
        self.folder = Path(session_dir)
        self._flush()

    def propose(self, history, budget_remaining):
        config = self.inner.propose(history, budget_remaining)
        self.events.append({'turn': len(history), 'budget_remaining': budget_remaining,
                            'config': config.to_dict(), 'rule': getattr(self.inner, 'last_rule', None)})
        self.pending = (config, config)
        self._flush()  # Accepted configuration is journaled before the caller can run ML.
        return config

    def reject(self, config, reason):
        require(self.pending is not None and self.pending[0].experiment_id == config.experiment_id,
                'Rejection differs from journal pending proposal')
        self.inner.reject(self.pending[1], reason)
        self.events[-1]['rejection'] = reason
        self.pending = None
        self._flush()

    def observe(self, result):
        if result.config is None:
            self.inner.observe(result)
        else:
            require(self.pending is not None and self.pending[0].experiment_id == result.experiment_id,
                    'Result differs from journal pending proposal')
            generated = self.pending[1]
            self.inner.observe(replace(result, experiment_id=generated.experiment_id,
                config=replace(result.config, experiment_id=generated.experiment_id)))
            self.pending = None
        self._flush()

    def on_session_resume(self, session_dir, history):
        folder = Path(session_dir)
        events = json.loads((folder / 'proposals.json').read_text())['events']
        checkpoint = json.loads((folder / 'checkpoint.json').read_text()) if (folder / 'checkpoint.json').exists() else {}
        pending_payload = checkpoint.get('config') if checkpoint.get('turn') == len(history) else None
        pending = decode_config(pending_payload, self.registry) if pending_payload else None
        by_id = {r.experiment_id: r for r in history if r.config}
        seen = set()
        budget = json.loads((folder / 'session.json').read_text())['budget']
        previous_turn = -1
        observed_failures = set()
        for index, event in enumerate(events):
            turn = event['turn']
            require(type(turn) is int and previous_turn <= turn <= len(history), 'Invalid journal turn')
            require(event['budget_remaining'] == budget - turn, 'Journal budget mismatch')
            previous_turn = turn
            for completed_turn in range(turn):
                if history[completed_turn].config is None and completed_turn not in observed_failures:
                    self.inner.observe(history[completed_turn])
                    observed_failures.add(completed_turn)
            recorded = decode_config(event['config'], self.registry)
            require(recorded.experiment_id not in seen, 'Duplicate journal experiment ID')
            seen.add(recorded.experiment_id)
            generated = self.inner.propose(history[:turn], budget - turn)
            require(normalize_config(generated, self.registry).signature() == recorded.signature(),
                    'Deterministic replay differs from recorded proposal')
            require(recorded.dataset == self.dataset and recorded.seed == self.seed, 'Journal identity mismatch')
            if recorded.experiment_id in by_id:
                result = by_id[recorded.experiment_id]
                require(history[turn].experiment_id == result.experiment_id and
                        normalize_config(result.config, self.registry) == recorded and 'rejection' not in event,
                        'Journal differs from committed result')
                self.inner.observe(replace(result, experiment_id=generated.experiment_id,
                    config=replace(result.config, experiment_id=generated.experiment_id)))
            elif pending and recorded.experiment_id == pending.experiment_id:
                require(recorded == pending and index == len(events) - 1 and 'rejection' not in event,
                        'Pending checkpoint differs from proposal journal')
                self.pending = (recorded, generated)
            else:
                # A reserved but uncommitted proposal remains spent after a crash.
                self.inner.reject(generated, event.get('rejection', 'interrupted_before_acceptance'))
        require(set(by_id) <= seen, 'Committed results missing from proposal journal')
        require(pending is None or self.pending is not None, 'Pending configuration missing from proposal journal')
        for completed_turn, result in enumerate(history):
            if result.config is None and completed_turn not in observed_failures:
                self.inner.observe(result)
        self.events, self.folder = events, folder

    def on_session_end(self):
        self._flush()
