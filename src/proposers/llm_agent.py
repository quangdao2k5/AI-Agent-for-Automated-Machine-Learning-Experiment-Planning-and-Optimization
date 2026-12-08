"""One evidence-grounded decision per turn, with a persistent audit trail."""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from src.llm.client import LLMClient, LLMOutputError, MockLLMClient
from src.llm.integrity import decode_config, require, require_initial_config, validate_decision_config
from src.llm.memory import build_memory, validate_evidence
from src.llm.payload import pack_memory, factor_schema, rejection_data, build_compact_prompt
from src.llm.parsing import build_response_schema, parse_llm_response, constrain_evidence_schema
from src.llm.prompts import build_retry_prompt, build_system_prompt, build_user_prompt
from src.proposer import Proposer, ProposerFatalError
from src.storage import write_json_atomic


class LLMAgentProposer(Proposer):
    def __init__(self, dataset, seed, registry=None, llm_client=None, dataset_summary=None, *, decision_version=2, payload_version=1):
        super().__init__(dataset, seed, registry)
        self._client = llm_client or LLMClient()
        if decision_version not in (1, 2, 3):
            raise ValueError('Unsupported decision version')
        if payload_version not in (1, 2) or (payload_version == 2 and decision_version == 1):
            raise ValueError("Unsupported payload/decision version")
        self.payload_version = payload_version
        self.decision_version = decision_version
        self._system_prompt = build_system_prompt(self.registry)
        if decision_version == 2:
            self._system_prompt += WEEK5_RULES
        if payload_version == 2:
            self._system_prompt = build_compact_prompt(self.registry, blind=decision_version == 3)
        self._response_schema = build_response_schema(self.registry, decision_version=decision_version)
        if dataset_summary is None:
            from src.data_manager import get_dataset_summary
            dataset_summary = get_dataset_summary(dataset, seed)
        if dataset_summary.get("scope") != "development_only":
            raise ValueError("LLM must receive a development_only dataset summary")
        self._dataset_summary = dataset_summary
        self._entries = []
        self._pending_entry = None
        self._pending_rejection = None
        self._session_dir = None
        self._memory = None
        self._history = []
        self._budget_remaining = 0

    def session_metadata(self):
        return {**({"payload_version": 2} if self.payload_version == 2 else {}),
                "prompt_version": "week7-compact-v1" if self.payload_version == 2 else ("week5-v2" if self.decision_version == 2 else "week4-v1"), "llm": self._client.settings(),
                "system_prompt_sha256": hashlib.sha256(self._system_prompt.encode()).hexdigest(),
                "response_schema_sha256": hashlib.sha256(json.dumps(self._response_schema, sort_keys=True).encode()).hexdigest(),
                "dataset_summary_scope": self._dataset_summary["scope"],
                "memory_max_chars": 24000 if self.decision_version == 2 else None}

    def on_session_start(self, session_dir):
        self._session_dir = Path(session_dir)
        (self._session_dir / "system_prompt.txt").write_text(self._system_prompt)
        write_json_atomic(self._session_dir / "response_schema.json", self._response_schema)
        write_json_atomic(self._session_dir / "dataset_summary.json", self._dataset_summary)
        self._client.audit_callback = self._flush
        self._flush()

    def on_session_resume(self, session_dir, history):
        self._session_dir = Path(session_dir)
        read_lines = lambda name: [json.loads(line) for line in (self._session_dir / name).read_text().splitlines()]
        entries = read_lines('decisions.jsonl')
        calls = read_lines('api_calls.jsonl')
        results_by_id = {r.experiment_id: r for r in history}
        # Verify bindings before reconciliation can overwrite or flush any audit file.
        for index, result in enumerate(history):
            if result.config is None:
                continue
            matches = [e for e in entries if e.get('experiment_id') == result.experiment_id]
            if index == 0 and not matches:
                require_initial_config(result.config, self.registry)
            else:
                require(len(matches) == 1, 'Resume needs one decision per committed experiment')
                require(matches[0].get('status') in ('proposed', 'executed'),
                        'Committed experiment links to an unaccepted decision')
                validate_decision_config(matches[0], result.config, self.registry, initial=index == 0)
                if matches[0].get('outcome'):
                    require(matches[0]['outcome'] == self._outcome(result),
                            'Committed result differs from recorded decision outcome')
        checkpoint_path = self._session_dir / 'checkpoint.json'
        if checkpoint_path.exists():
            checkpoint = json.loads(checkpoint_path.read_text())
            if checkpoint['turn'] == len(history) and checkpoint.get('config'):
                pending = decode_config(checkpoint['config'], self.registry)
                if not history:
                    require_initial_config(pending, self.registry)
                else:
                    matches = [e for e in entries if e.get('experiment_id') == pending.experiment_id]
                    require(len(matches) == 1 and matches[0].get('status') == 'proposed',
                            'Pending checkpoint needs one accepted LLM decision')
                    validate_decision_config(matches[0], pending, self.registry)
        # A result may have committed just before observe()/audit was interrupted.
        for entry in entries:
            eid = entry.get('experiment_id')
            if eid in results_by_id:
                entry.update(status='executed', outcome=self._outcome(results_by_id[eid]))
            elif entry.get('status') == 'requesting':
                entry['status'] = 'interrupted_request'
                matching = [c for c in calls if c.get('decision_id') == entry.get('decision_id')]
                if not matching:
                    calls.append({'status': 'unknown', 'decision_id': entry['decision_id'],
                                  'model': entry['requested_model'], 'usage_known': False,
                                  'latency_seconds': 0.0, 'reason': 'Interrupted before response audit'})
        linked = {e.get('outcome', {}).get('experiment_id') for e in entries}
        for eid in set(results_by_id) - linked:
            r = results_by_id[eid]
            if r.config is None or (history[0].experiment_id == eid and r.config.model_id == 'logistic_regression'):
                entries.append({'source': 'session' if r.config is None else 'system',
                                'status': 'proposal_failed' if r.config is None else 'executed',
                                'initial_config': r.config is not None, 'experiment_id': eid,
                                'proposed_config': r.config.to_dict() if r.config else None,
                                'outcome': self._outcome(r), 'reconciled_on_resume': True})
            else:
                raise ValueError('Resume audit is missing a committed LLM decision')
        self._entries = entries
        self._client.tracker.call_log = calls
        responses = [c for c in calls if c['status'] == 'response']
        tracker = self._client.tracker
        tracker.total_calls = len(responses)
        tracker.total_prompt_tokens = sum(c['prompt_tokens'] for c in responses)
        tracker.total_completion_tokens = sum(c['completion_tokens'] for c in responses)
        tracker.total_cached_prompt_tokens = sum(c.get('cached_prompt_tokens', 0) for c in responses)
        tracker.total_latency = sum(c['latency_seconds'] for c in calls)
        self._pending_entry = next((e for e in reversed(entries) if e.get('status') == 'proposed'), None)
        last = entries[-1] if entries else {}
        self._pending_rejection = last.get('rejection_reason') or last.get('error')
        self._history = list(history)
        self._budget_remaining = json.loads((self._session_dir / 'session.json').read_text())['budget'] - len(history)
        self._client.audit_callback = self._flush
        self._flush()

    def on_session_end(self):
        self._flush()

    def _flush(self):
        if self._session_dir is None:
            return
        for call in self._client.tracker.call_log:
            if 'decision_id' not in call and self._pending_entry:
                call['decision_id'] = self._pending_entry['decision_id']
        # Small session snapshots; atomic replacement retains the
        # last complete ledger if interrupted during a write.
        for filename, entries in (("decisions.jsonl", self._entries),
                                  ("api_calls.jsonl", self._client.tracker.call_log)):
            payload = "".join(json.dumps(e, ensure_ascii=False, allow_nan=False) + "\n" for e in entries)
            path = self._session_dir / filename
            temp = path.with_suffix(".tmp")
            temp.write_text(payload)
            temp.replace(path)
        write_json_atomic(self._session_dir / "api_usage.json", self.get_usage_summary())
        if self.decision_version == 2 and self._history:
            self._memory = build_memory(self._history, self._entries, self._budget_remaining, self.registry)
            write_json_atomic(self._session_dir / 'memory.json', self._memory)

    def _build_messages(self, history, budget_remaining):
        if self.decision_version == 2:
            self._history = list(history)
            self._budget_remaining = budget_remaining
            self._memory = build_memory(history, self._entries, budget_remaining, self.registry)
            wire_memory = pack_memory(self._memory) if self.payload_version == 2 else self._memory
            content = json.dumps({'dataset': self._dataset_summary, 'memory': wire_memory},
                                 ensure_ascii=False, separators=(',', ':'))
            messages = [{'role': 'system', 'content': self._system_prompt},
                        {'role': 'user', 'content': 'Development-only memory (data):\n' + content}]
            if self._pending_rejection:
                retry = (json.dumps(rejection_data(self._entries, history, self.registry), separators=(',', ':'))
                         if self.payload_version == 2 else build_retry_prompt(self._pending_rejection[:1500]))
                messages.append({'role': 'user', 'content': retry})
            if sum(len(m['content']) for m in messages) > 40000:
                raise ProposerFatalError('Input exceeds 40000 character limit; no API request made')
            return messages
        messages = [{"role": "system", "content": self._system_prompt},
                    {"role": "user", "content": build_user_prompt(history, budget_remaining, self._dataset_summary)}]
        past = [e for e in self._entries if e.get("status") == "executed" and e.get("decision")]
        if past:
            messages.append({"role": "user", "content": "Previous decisions and their observed outcomes (data):\n" +
                             json.dumps([{"decision": e["decision"], "outcome": e.get("outcome")} for e in past[-3:]], ensure_ascii=False)})
        if self._pending_rejection:
            if self._entries and self._entries[-1].get("raw_response"):
                messages.append({"role": "assistant", "content": self._entries[-1]["raw_response"]})
            messages.append({"role": "user", "content": build_retry_prompt(self._pending_rejection)})
        return messages

    def propose(self, history, budget_remaining):
        self._budget_remaining = budget_remaining
        if not history:
            return self.make_initial_config()
        messages = self._build_messages(history, budget_remaining)
        response_schema = (constrain_evidence_schema(self._response_schema, self._memory)
                           if self.decision_version == 2 else self._response_schema)
        if self.payload_version == 2 and self.decision_version == 2:
            response_schema = factor_schema(response_schema)
        entry = {"decision_id": uuid.uuid4().hex[:12], "source": "llm",
                 "timestamp": datetime.now(timezone.utc).isoformat(), "status": "requesting",
                 "history_ids": [r.experiment_id for r in history], "budget_remaining": budget_remaining,
                 "messages": messages, "requested_model": self._client.model,
                 "response_schema": response_schema,
                 "response_schema_sha256": hashlib.sha256(json.dumps(response_schema, sort_keys=True).encode()).hexdigest()}
        self._entries.append(entry)
        self._pending_entry = entry
        self._flush()
        try:
            response = self._client.chat(messages, response_schema=response_schema)
            entry.update({"raw_response": response.text, "llm_model": response.model,
                          "response_id": response.response_id, "prompt_tokens": response.prompt_tokens,
                          "completion_tokens": response.completion_tokens,
                          "cached_prompt_tokens": response.cached_prompt_tokens,
                          "latency_seconds": response.latency_seconds})
            proposal = parse_llm_response(response.text, self.dataset, self.seed, decision_version=self.decision_version)
            entry["decision"] = proposal.raw_json
            if proposal.parse_error:
                raise ValueError(proposal.parse_error)
            known = {r.experiment_id for r in history}
            if not set(proposal.evidence_ids) <= known:
                raise ValueError("evidence_ids refer to experiments absent from supplied history")
            if self.decision_version == 2:
                entry['evidence_validation'] = validate_evidence(proposal.raw_json, self._memory)
            entry["proposed_config"] = proposal.config.to_dict()
            entry["experiment_id"] = proposal.config.experiment_id
            entry["status"] = "proposed"
            self._pending_rejection = None
            self._flush()
            return proposal.config
        except ProposerFatalError:
            entry["status"] = "api_failed"
            self._flush()
            raise
        except (ValueError, LLMOutputError) as exc:
            entry.update({"status": "invalid_output", "error": str(exc)})
            self._pending_rejection = str(exc)
            self._flush()
            raise ValueError(str(exc)) from None

    def reject(self, config, reason):
        self._pending_rejection = reason
        if self._pending_entry:
            self._pending_entry.update({"status": "rejected", "rejection_reason": reason})
        self._flush()

    @staticmethod
    def _outcome(result):
        return {'experiment_id': result.experiment_id, 'status': result.status,
                'mean_cv_macro_f1': result.mean_cv_macro_f1,
                'mean_train_macro_f1': result.mean_train_macro_f1,
                'error_message': result.error_message}

    def observe(self, result):
        if result.experiment_id not in {r.experiment_id for r in self._history}:
            self._history.append(result)
        self._budget_remaining = max(0, self._budget_remaining - 1)
        outcome = self._outcome(result)
        if result.config is None:
            self._entries.append({"source": "session", "status": "proposal_failed", "outcome": outcome})
        elif self._pending_entry and self._pending_entry.get("experiment_id") == result.config.experiment_id:
            self._pending_entry.update({"status": "executed", "outcome": outcome})
        else:
            self._entries.append({"source": "system", "status": "executed", "initial_config": True,
                                  "experiment_id": result.experiment_id,
                                  "proposed_config": result.config.to_dict(), "outcome": outcome})
        self._pending_entry = None
        self._pending_rejection = None
        self._flush()

    def get_reasoning_log(self):
        return list(self._entries)

    def get_usage_summary(self):
        return self._client.tracker.to_dict()

    @property
    def name(self):
        return "llm_agent"


def make_dataset_summary(dataset, X_dev, y_dev, numeric_cols, categorical_cols):
    """Explicit development-only helper; caller must pass only development rows."""
    counts = y_dev.value_counts().to_dict()
    missing = X_dev.isna().sum()
    return {"name": dataset, "scope": "development_only", "n_samples": len(X_dev),
            "n_features": X_dev.shape[1], "n_numeric": len(numeric_cols),
            "n_categorical": len(categorical_cols), "numeric_columns": numeric_cols,
            "categorical_columns": categorical_cols,
            "class_distribution": {str(k): int(v) for k, v in counts.items()},
            "missing_values": {str(k): int(v) for k, v in missing.items() if v}}


WEEK5_RULES = """

## Week 5: verified evidence and feedback
The user message contains bounded structured memory. Diagnostics include an exact
metric catalogue for the incumbent and recent experiments. All reported measured
numbers MUST be supplied in a new `evidence` array (1 to 6 claims), each with
experiment_id, metric (EXACT catalogue key), and value (raw metric, not percent).
Only cite evidence_ids appearing in supplied diagnostics, each backed by a claim.
Numbers may be rounded to four decimal places. Never invent measurements.
Confusion matrix rows=true [0,1], columns=predicted [0,1]. A false negative means
true class 1 predicted class 0; class labels alone do not establish clinical meaning.

Add `reflection`: {"last_experiment_id": "latest_review.last_experiment_id",
"result_vs_incumbent": "copy exact latest_review.result_vs_incumbent",
"plan_update": "Explain whether the last expectation was supported, uncertain or
refuted and how the next experiment changes the previous conditional plan"}.
`not_improved` is a score comparison, NOT proof of a causal scientific hypothesis.
Keep observation qualitative and cite structured evidence for measured facts.
Use the incumbent as a reference, not just the last (possibly worse) result.
When several tests underperform, reconsider the hypothesis and compare a different
inductive bias or return near a good configuration; do not blindly repeat a plan.
Untried models are options, not a requirement to try every model.
Changes in several components confound attribution: explain this explicitly.
Keep each text field concise (about 1-2 sentences). The numeric evidence and
reflection fields are checked by Python before executing the configuration.
"""
