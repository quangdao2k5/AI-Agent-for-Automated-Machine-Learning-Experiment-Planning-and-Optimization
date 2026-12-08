"""Versioned v3 adapters; no edits to frozen historical execution sources."""
from dataclasses import replace
import json
from pathlib import Path

from scripts.grounded_runtime_v2.runtime import isolated_module, make_agent as make_v2
from scripts.grounded_runtime.client import GroundedClient
from src.llm.integrity import decode_config, validate_decision_config
from src.validator import normalize_config
from scripts.grounded_runtime_v3 import decision

ROOT = Path(__file__).resolve().parents[2]


def validate_bound_decision(entry, config, registry, *, initial=False):
    if initial:
        return validate_decision_config(entry, config, registry, initial=True)
    if entry.get('source') != 'llm' or entry.get('experiment_id') != config.experiment_id:
        raise ValueError('Decision identity mismatch')
    expected = normalize_config(config, registry)
    if decode_config(entry.get('proposed_config'), registry) != expected:
        raise ValueError('Decision execution configuration mismatch')
    if json.loads(entry.get('raw_response', '')) != entry.get('decision'):
        raise ValueError('Original response changed')
    parsed = decision.parse_wire(entry['raw_response'], config.dataset, config.seed)
    if parsed.parse_error or parsed.config is None:
        raise ValueError('Invalid original v3 response')
    canonical = replace(parsed.config, experiment_id=config.experiment_id)
    if normalize_config(canonical, registry) != expected:
        raise ValueError('Original response differs from execution config')
    context = json.loads(entry['messages'][1]['content'].split('\n', 1)[1])
    decision.validate_evidence(parsed.raw_json, context['memory'])


_agent = isolated_module('scripts.grounded_runtime_v3._agent', ROOT/'src/proposers/llm_agent.py')
_agent.build_memory = decision.build_memory
_agent.build_response_schema = decision.build_response_schema
_agent.constrain_evidence_schema = decision.constrain_evidence_schema
_agent.parse_llm_response = decision.parse_wire
_agent.validate_evidence = decision.validate_evidence
_agent.validate_decision_config = validate_bound_decision


class ProtocolAwareAgent(_agent.LLMAgentProposer):
    def session_metadata(self):
        return {**super().session_metadata(), 'prompt_version': 'grounded-protocol-v3',
                'memory_version': 'grounded-protocol-v3',
                'decision_schema_extension': 'typed_plan+change_summary+latest_plan_binding'}


def make_agent(bundle, client):
    request = bundle.case['request']
    agent = ProtocolAwareAgent(request['dataset'], request['seed'], llm_client=client,
        decision_version=2, payload_version=1,
        dataset_summary=_agent.make_dataset_summary(request['dataset'], bundle.X, bundle.y, bundle.columns, []))
    agent._system_prompt = make_v2(bundle, client)._system_prompt + '''

Protocol-bound decisions (grounded v3):
All experiments use the SAME fixed development folds, seed and metric. You cannot
repeat CV, change folds/seeds, engineer features, access test data, or request new models.
Do not propose these operations, even conditionally. An identical configuration is rejected.
conditional_plan is an OBJECT with if_improved and otherwise. Each value must be an exact
action ID from allowed_plan_actions, not prose. This records a tentative next operation,
not a command to execute now and not a promise that its outcome is known.
latest_test binds the hypothesis, expectation and conditional plan actually tested by
the MOST RECENT experiment. Review that experiment, not a different recent hypothesis.
Copy latest_test.plan_experiment_id to reflection.reviewed_plan_experiment_id (null at
initialization); use its tested_expectation and actual changes when writing plan_update.
Compare the proposed config against proposal_reference (the measured incumbent).
change_summary must list EXACT changed_components and the reference_experiment_id.
For same-model changes, name each hyperparameters.<name> separately. When changing model,
use 'model' for the family together with its intrinsic hyperparameters. Always count
preprocessing.numeric_imputation, preprocessing.numeric_scaling and class_weight separately.
attribution is no_change/ single_component/ joint_change for zero/one/multiple components.
If joint_change, acknowledge confounding; never claim that one component alone caused a gain.
Even a single-component CV improvement supports a hypothesis, it does not establish causality.
Use latest_review for the measured improvement; do not equate target difficulty with its gap.
'''
    return agent


_runner = isolated_module('scripts.grounded_runtime_v3._runner', ROOT/'scripts/grounded_runtime/runner.py')


def source_hashes():
    from scripts.grounded_runtime_v2.runtime import source_hashes as prior_sources
    from scripts.grounded_suite import sha
    paths = [*sorted((ROOT/'scripts/grounded_runtime_v3').glob('*.py')),
             ROOT/'scripts/run_grounded_stage2.py', ROOT/'configs/grounded_stage2_v3.json']
    return {**prior_sources(), **{str(p.relative_to(ROOT)): sha(p) for p in paths}}


_runner.make_agent = make_agent
_runner.source_hashes = source_hashes
_runner.validate_bound_decision = validate_bound_decision
load_case = _runner.load_case
run_case = _runner.run_case


class StageClient(GroundedClient):
    def settings(self):
        return {**super().settings(), 'runtime': 'grounded-protocol-v3',
                'budget_authorization': 'grounded-study-20261105-5usd'}
