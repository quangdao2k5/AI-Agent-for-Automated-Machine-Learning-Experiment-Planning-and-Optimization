"""Run an explicit staged calibration slice. Default is offline preflight only."""
import argparse
from contextlib import ExitStack
import fcntl
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.grounded_runtime_v2.runtime import load_case, make_agent, run_case, source_hashes, StageClient
from scripts.grounded_runtime.budget import prior_spend, spend, admission
from scripts.grounded_suite import read, sha
from scripts.run_budget_calibration import read_rows
from src.llm.client import LLMUsageTracker
from src.storage import write_json_atomic

OUT = ROOT/'artifacts/week7/grounded_stage1_v2'
CONFIG = ROOT/'configs/grounded_stage1_v2.json'


class OfflineClient:
    model = 'offline-preflight'
    def __init__(self):
        self.tracker = LLMUsageTracker()
        self.audit_callback = None
    def settings(self):
        return {'model': self.model}
    def chat(self, *args, **kwargs):
        raise AssertionError('Preflight must not call API')


def preflight(config):
    bundles = []
    for case_id in config['allowed_case_ids']:
        bundle = load_case(case_id)
        if bundle.case['request']['role'] != 'calibration':
            raise ValueError('Stage 1 must not tune from validation results')
        agent = make_agent(bundle, OfflineClient())
        messages = agent._build_messages([bundle.baseline], config['max_ml_slots'] - 1)
        wire = json.dumps(messages)
        if any(key in wire for key in ('witness_config', 'reference_cv', 'result_file')):
            raise ValueError('Private reference leaked')
        if agent._memory['latest_review']['result_vs_incumbent'] != 'initial_baseline':
            raise ValueError('Initialization semantics not corrected')
        bundles.append(bundle)
    if len({b.case['group'] for b in bundles}) != 6 or len(bundles) != 6:
        raise ValueError('Stage 1 must cover exactly six groups')
    rows = read_rows(OUT/'ledger.jsonl')
    report = {'cases': [b.case for b in bundles], 'new_api_calls': 0,
              'new_study_cap_usd': config['shared_cap_usd'],
              'stage_cap_usd': config['stage_cap_usd'],
              'new_study_conservative_usd': float(prior_spend(ROOT, config) + spend(rows)),
              'prior_ledgers': config['prior_ledgers'], 'initialization_verified': True}
    write_json_atomic(OUT/'preflight.json', report)
    return bundles


def summary(config):
    rows = read_rows(OUT/'ledger.jsonl')
    summaries = [read(p) for p in sorted((OUT/'live').glob('*/summary.json'))]
    result = {'sessions': summaries, 'api_attempts': len(rows),
              'known_stage_usd': float(spend(rows, False)),
              'conservative_stage_usd': float(spend(rows)),
              'new_study_conservative_usd': float(prior_spend(ROOT, config) + spend(rows)),
              'new_study_remaining_usd': float(config['shared_cap_usd'] - float(prior_spend(ROOT, config) + spend(rows))),
              'probe_v1_included_once': True, 'old_studies_charged_to_new_budget': False,
              'six_group_caps_validated': False}
    write_json_atomic(OUT/'summary.json', result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--phase', choices=('initial', 'trajectory'), default='initial')
    args = parser.parse_args()
    config = read(CONFIG)
    OUT.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        locks = [(ROOT/item['path']).parent/'.lock' for item in config['prior_ledgers']] + [OUT/'.lock']
        for path in locks:
            lock = stack.enter_context(path.open('a'))
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        bundles = preflight(config)
        if not args.live:
            print(json.dumps(read(OUT/'preflight.json')))
            return
        contract = {'config': config, 'sources': source_hashes()}
        path = OUT/'live_contract.json'
        if path.exists():
            if read(path) != contract:
                raise ValueError('Live contract changed')
        else:
            write_json_atomic(path, contract)
            for relative in contract['sources']:
                archived = OUT/'source_archive'/relative
                archived.parent.mkdir(parents=True, exist_ok=True)
                archived.write_bytes((ROOT/relative).read_bytes())
        if args.phase == 'trajectory':
            gate = read(OUT/'initial_review.json')
            if not gate.get('approved_for_trajectory'):
                raise ValueError('Initial reasoning review required')
            for relative, digest in gate['initial_response_hashes'].items():
                entries = [e for e in read_rows(ROOT/relative) if e.get('source') == 'llm' and e.get('raw_response')]
                if not entries or hashlib.sha256(entries[0]['raw_response'].encode()).hexdigest() != digest:
                    raise ValueError('Initial decisions changed since review')
        slots = 2 if args.phase == 'initial' else config['stage_pause_after_slots']
        for bundle in bundles:
            case_id = bundle.case['request']['request_id']
            folder = OUT/'live'/case_id
            client = StageClient(ROOT, config, OUT/'ledger.jsonl', case_id)
            run_case(bundle, client, folder, config, resume=(folder/'session.json').exists(), pause_after_slots=slots)
            print(json.dumps(summary(config)), flush=True)
        summary(config)


if __name__ == '__main__':
    main()
