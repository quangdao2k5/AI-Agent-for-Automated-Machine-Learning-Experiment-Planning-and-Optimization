"""Keep v3 history immutable; bind execution through the corrected v4 parser."""
from pathlib import Path
from dataclasses import replace
import json
from scripts.grounded_runtime_v2.runtime import isolated_module, make_agent as make_v2
from scripts.grounded_runtime_v3.runtime import source_hashes as v3_sources
from scripts.grounded_runtime.client import GroundedClient
from scripts.grounded_runtime_v4 import decision
from src.proposer import ProposerFatalError
from src.llm.integrity import decode_config, validate_decision_config
from src.validator import normalize_config

ROOT = Path(__file__).resolve().parents[2]

def validate_bound_decision(entry, config, registry, *, initial=False):
    if initial:
        return validate_decision_config(entry, config, registry, initial=True)
    if entry.get('source') != 'llm' or entry.get('experiment_id') != config.experiment_id:
        raise ValueError('Decision identity mismatch')
    expected = normalize_config(config, registry)
    if decode_config(entry.get('proposed_config'), registry) != expected:
        raise ValueError('Decision execution configuration mismatch')
    if json.loads(entry.get('raw_response','')) != entry.get('decision'):
        raise ValueError('Original response changed')
    parsed = decision.parse_wire(entry['raw_response'],config.dataset,config.seed)
    if parsed.parse_error or parsed.config is None:
        raise ValueError('Invalid original v4 response')
    if normalize_config(replace(parsed.config,experiment_id=config.experiment_id),registry) != expected:
        raise ValueError('Original response differs from execution config')
    memory = json.loads(entry['messages'][1]['content'].split('\n',1)[1])['memory']
    decision.validate_evidence(parsed.raw_json,memory)


_agent = isolated_module('scripts.grounded_runtime_v4._agent', ROOT/'src/proposers/llm_agent.py')
for name in ('build_memory','build_response_schema','constrain_evidence_schema','parse_wire','validate_evidence'):
    setattr(_agent, 'parse_llm_response' if name=='parse_wire' else name, getattr(decision,name))
_agent.validate_decision_config = validate_bound_decision


class DerivedFactsAgent(_agent.LLMAgentProposer):
    def session_metadata(self):
        return {**super().session_metadata(), 'prompt_version':'grounded-derived-v4',
                'memory_version':'grounded-protocol-v3',
                'decision_schema_extension':'typed_plan+latest_plan_binding;python_change_inventory'}


def make_agent(bundle, client):
    r=bundle.case['request']
    agent=DerivedFactsAgent(r['dataset'],r['seed'],llm_client=client,decision_version=2,payload_version=1,
        dataset_summary=_agent.make_dataset_summary(r['dataset'],bundle.X,bundle.y,bundle.columns,[]))
    agent._system_prompt=make_v2(bundle,client)._system_prompt+'''

Fixed protocol: SAME development folds, seed and metric in every experiment.
You cannot repeat CV, change splits/seeds, engineer features, use test data or new models.
Never propose those operations, even conditionally. Duplicate configurations are rejected.
conditional_plan is an OBJECT: if_improved and otherwise must each be an exact action ID
from allowed_plan_actions. It is a tentative next action, not an immediate execution.
latest_test contains the hypothesis/expectation/plan for the MOST RECENT experiment.
Review that exact test; copy its plan_experiment_id into reflection.reviewed_plan_experiment_id
(null at initialization). Distinguish the latest result from the best measured incumbent.
Python derives actual component changes by comparing configs; do not output a change_summary.
Use latest_test.actual_changes_vs_previous_incumbent when discussing past changes.
For your new config, acknowledge confounding if changing model together with preprocessing
or class weight, or several hyperparameters. Even one change does not establish causality.
'''
    return agent


_runner=isolated_module('scripts.grounded_runtime_v4._runner',ROOT/'scripts/grounded_runtime/runner.py')


def source_hashes():
    from scripts.grounded_suite import sha
    paths=[*sorted((ROOT/'scripts/grounded_runtime_v4').glob('*.py')),ROOT/'scripts/run_grounded_stage3.py',ROOT/'configs/grounded_stage3_v4.json']
    return {**v3_sources(),**{str(p.relative_to(ROOT)):sha(p) for p in paths}}


_runner.make_agent=make_agent
_runner.source_hashes=source_hashes
_runner.validate_bound_decision=validate_bound_decision
load_case=_runner.load_case
run_case=_runner.run_case


class StageClient(GroundedClient):
    def settings(self):
        return {**super().settings(),'runtime':'grounded-derived-v4',
                'budget_authorization':'grounded-study-20261105-5usd'}

    def chat(self,*args,**kwargs):
        if (self.ledger.parent/'STOP').exists():
            raise ProposerFatalError('Stage stopped before API request; no reservation or call')
        return super().chat(*args,**kwargs)
