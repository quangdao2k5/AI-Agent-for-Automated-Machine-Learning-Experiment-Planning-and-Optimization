"""Reuse frozen control flow in isolated modules, with explicit initialization semantics.

No process-wide monkey-patching: v1 and v2 can coexist in tests. The source files
loaded below, plus this adapter, are pinned by each live session contract.
"""
import importlib.util
import json
import sys
from pathlib import Path

from src.llm.memory import build_memory as original_memory
from src.llm.payload import build_compact_prompt
from scripts.policy_json_adapter import parse_wire
from scripts.grounded_runtime.runner import validate_bound_decision
from scripts.grounded_runtime.client import GroundedClient

ROOT = Path(__file__).resolve().parents[2]


def isolated_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def build_memory(history, entries, budget_remaining, registry, **kwargs):
    memory = original_memory(history, entries, budget_remaining, registry, **kwargs)
    review = memory['latest_review']
    if review is not None:
        initial = len(history) == 1
        review['phase'] = 'initialization' if initial else 'feedback'
        review['has_previous_experiment'] = not initial
        review['has_previous_agent_plan'] = any(
            e.get('status') == 'executed' and e.get('decision') for e in entries)
        if initial and history[0].status == 'success':
            review['result_vs_incumbent'] = 'initial_baseline'
    return memory


_agent = isolated_module('scripts.grounded_runtime_v2._agent', ROOT/'src/proposers/llm_agent.py')
_agent.build_memory = build_memory
_agent.parse_llm_response = parse_wire
_agent.validate_decision_config = validate_bound_decision


class InitializationAwareAgent(_agent.LLMAgentProposer):
    def session_metadata(self):
        return {**super().session_metadata(), 'prompt_version': 'grounded-initialization-v2',
                'memory_version': 'grounded-initialization-v2',
                'decision_schema_extension': 'initial_baseline'}


def make_agent(bundle, client):
    request = bundle.case['request']
    agent = InitializationAwareAgent(request['dataset'], request['seed'], llm_client=client,
        decision_version=2, payload_version=1,
        dataset_summary=_agent.make_dataset_summary(request['dataset'], bundle.X, bundle.y, bundle.columns, []))
    agent._response_schema['properties']['reflection']['properties']['result_vs_incumbent']['enum'].append('initial_baseline')
    prompt = build_compact_prompt(agent.registry)
    prompt = prompt.replace('Each metrics pair [i,value]\nmeans metric_keys[i]=value;',
                            'Metrics are explicit name-to-value dictionaries;')
    prompt = prompt.replace('tried_config_table.ids\nalign with its rows.',
                            'tried_configs lists the configurations already tried.')
    prompt = prompt.replace('explain whether the last expectation was supported, refuted or uncertain and revise the previous\nconditional plan.',
        'when has_previous_agent_plan is true, assess the recorded expectation against feedback and update it.\n'
        'When phase=initialization, initial_baseline establishes the first measured reference: there is no\n'
        'predecessor, measured improvement, tested Agent hypothesis, or previous conditional plan.\n'
        'Describe what the baseline suggests and propose a first test, without claiming prior confirmation.\n'
        'A train-validation gap suggests possible overfitting; it does not prove a cause.')
    goal = {key: request[key] for key in ('objective', 'metric', 'baseline_cv', 'target_cv') if key in request}
    agent._system_prompt = prompt + '\nFixed optimization request: ' + json.dumps(goal) + (
        '\nThe runner stops immediately when the measured incumbent reaches target_cv.' if 'target_cv' in goal else
        '\nImprove the best measured score within the supplied experiment budget; no known optimum is provided.')
    return agent


_runner = isolated_module('scripts.grounded_runtime_v2._runner', ROOT/'scripts/grounded_runtime/runner.py')


def source_hashes():
    from scripts.grounded_runtime.runner import source_hashes as original_hashes
    from scripts.grounded_suite import sha
    paths = [*sorted((ROOT/'scripts/grounded_runtime_v2').glob('*.py')),
             ROOT/'scripts/run_grounded_stage.py', ROOT/'configs/grounded_stage1_v2.json',
             ROOT/'scripts/run_budget_calibration.py', ROOT/'configs/experiment_space.json',
             ROOT/'scripts/attainable_target_gate.py', ROOT/'scripts/verify_published_targets.py']
    return {**original_hashes(), **{str(p.relative_to(ROOT)): sha(p) for p in paths}}


_runner.make_agent = make_agent
_runner.source_hashes = source_hashes
load_case = _runner.load_case
run_case = _runner.run_case


class StageClient(GroundedClient):
    def settings(self):
        return {**super().settings(), 'runtime': 'grounded-initialization-v2',
                'budget_authorization': 'grounded-study-20261105-5usd'}
