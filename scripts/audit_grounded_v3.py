"""Rebuild each paid prompt's memory from committed history; no API or ML calls."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.grounded_runtime_v3 import decision, runtime
from scripts.grounded_suite import read, sha
from scripts.run_budget_calibration import read_rows
from src.registry import get_registry
from src.schemas import ExperimentResult
from src.storage import write_json_atomic
import scripts.summarize_grounded_stage as cost_report

OUT = ROOT/'artifacts/week7/grounded_stage2_v3'


def main():
    cost_report.OUT = OUT
    cost_report.analyze()
    report = OUT/'RESULTS.md'
    report.write_text(report.read_text().replace('giai đoạn 1', 'giai đoạn 2'))
    registry = get_registry()
    rows = []
    claims = 0
    for folder in sorted((OUT/'live').iterdir()):
        if not folder.is_dir():
            continue
        results = [ExperimentResult.from_dict(row) for row in read_rows(folder/'results.jsonl')]
        by_id = {result.experiment_id: result for result in results}
        entries = read_rows(folder/'decisions.jsonl')
        for index, entry in enumerate(entries):
            if entry.get('source') != 'llm':
                continue
            history = [by_id[eid] for eid in entry['history_ids']]
            memory = decision.build_memory(history, entries[:index], entry['budget_remaining'], registry)
            supplied = json.loads(entry['messages'][1]['content'].split('\n', 1)[1])['memory']
            if memory != supplied:
                raise ValueError('Reconstructed memory mismatch: '+entry['decision_id'])
            schema = decision.constrain_evidence_schema(decision.build_response_schema(registry), memory)
            if schema != entry['response_schema']:
                raise ValueError('Dynamic schema differs from actual request')
            checked = None
            if entry['status'] == 'executed':
                checked = decision.validate_evidence(entry['decision'], memory)
                if checked != entry['evidence_validation']:
                    raise ValueError('Recorded validation differs')
                runtime.validate_bound_decision(entry, by_id[entry['experiment_id']].config, registry)
                claims += checked['claims_checked']
            rows.append({'case_id': folder.name, 'decision_id': entry['decision_id'],
                         'status': entry['status'], 'memory_reconstructed': True, 'schema_reconstructed': True,
                         'structured_checks': checked, 'error': entry.get('error') or entry.get('rejection_reason'),
                         'free_text_semantics_verified': False})
    audit = {'api_calls_in_audit': 0, 'ml_runs_in_audit': 0, 'decisions_checked': len(rows),
             'accepted_decisions_checked': sum(r['status']=='executed' for r in rows),
             'claims_checked': claims, 'all_memory_and_schema_reconstructed': True,
             'full_prose_semantics_verified': False, 'rows': rows,
             'artifacts_sha256': {str(p.relative_to(ROOT)): sha(p) for p in [OUT/'analysis.json', OUT/'ledger.jsonl']}}
    write_json_atomic(OUT/'decision_audit.json', audit)
    print(json.dumps({k:v for k,v in audit.items() if k not in ('rows','artifacts_sha256')}))


if __name__ == '__main__':
    main()
