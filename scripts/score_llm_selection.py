"""Post-hoc operational score; does not modify the frozen model selection."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'artifacts/week7/model_selection_v1'
WEIGHTS = {'target': 50, 'gain': 30, 'validity': 20}


def main():
    data = json.loads((BASE / 'analysis.json').read_text())
    rows = []
    for model in data['ranking']:
        cases = [c for c in data['cases'] if c['model'] == model['model']]
        cap = sum(c['cap_usd'] for c in cases)
        target_cases = sum(c['objective'] == 'reach_target' for c in cases)
        assert cap > 0 and target_cases > 0
        unit = {
            'target': model['target_hits'] / target_cases,
            'gain': max(0, min(1, model['maximize_mean_relative_error_reduction'])),
            'validity': model['accepted_rate'],
        }
        within_caps = all(c['upper_usd'] <= c['cap_usd'] + 1e-12 for c in cases)
        points = {k: WEIGHTS[k] * v for k, v in unit.items()}
        rows.append({'model': model['model'], 'combined_cap_usd': cap,
                     'normalized': unit, 'points': points, 'all_cases_within_caps': within_caps, 'total': sum(points.values()) if within_caps else None})
    rows.sort(key=lambda r: (r['all_cases_within_caps'], r['total'] if r['total'] is not None else -1), reverse=True)
    result = {'version': 'posthoc-operational-score-v2',
              'declared_date': '2026-11-15', 'weights': WEIGHTS,
              'weight_origin': 'User specified target=50 and cost as eligibility gate; gain=30 validity=20 retained; post-hoc, not preregistered',
              'reasoning_quality_scored': False, 'changes_frozen_selection': False, 'ranking': rows}
    (BASE / 'posthoc_operational_scores.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
