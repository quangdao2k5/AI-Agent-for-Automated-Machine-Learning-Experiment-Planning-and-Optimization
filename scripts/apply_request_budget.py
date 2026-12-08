"""Route a new request using an already validated policy; never runs ML or an LLM."""
from scripts.request_policy_core import classify,VERSION

def _check_metadata(metadata, policy):
    bounds=policy['metadata_bounds']
    for name in ('n_samples','n_features','minority_fraction','missing_fraction'):
        if not bounds[name][0]<=metadata[name]<=bounds[name][1]:
            raise ValueError('Outside calibration metadata range: '+name)

def assign_budget(request,metadata,policy):
    if policy.get('classifier_version')!=VERSION or policy.get('status')!='validated_pilot':
        raise ValueError('A validated policy for this classifier is required')
    _check_metadata(metadata, policy)
    group=classify(request,metadata)
    cap=policy['groups'].get(group,{}).get('validated_cap_usd')
    if cap is None:raise ValueError('No validated cap for group '+group)
    return {'group':group,'session_cap_usd':cap,'model':policy['model'],
            'max_ml_slots':policy['max_ml_slots'],'policy_version':policy['version'],
            'scope':'pilot validated on synthetic tasks; no success guarantee'}


def assign_operating_budget(request, metadata, policy):
    """Return an evaluated spending ceiling and its observed quality status.

    Kept separate so a best-effort allocation can never pass as a certified cap.
    No training, model calls or adaptive budget increases happen here.
    """
    if policy.get('classifier_version') != VERSION or policy.get('status') != 'prospectively_evaluated_operating_policy':
        raise ValueError('A prospectively evaluated operating policy is required')
    _check_metadata(metadata, policy)
    group = classify(request, metadata)
    row = policy['groups'].get(group)
    if not row or row.get('operating_cap_usd') is None:
        raise ValueError('No operating cap for group ' + group)
    return {'group': group, 'session_cap_usd': row['operating_cap_usd'],
            'model': policy['model'], 'max_ml_slots': policy['max_ml_slots'],
            'policy_version': policy['version'], 'quality_gate_passed': row['quality_gate_passed'],
            'validation_successes': row['validation_successes'], 'validation_n': row['validation_n'],
            'mode': 'pilot_quality_passed' if row['quality_gate_passed'] else 'best_effort',
            'scope': 'Synthetic pilot scope; spend ceiling only, no promise to reach target.'}
