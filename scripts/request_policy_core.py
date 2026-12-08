"""Input-only request grouping and evidence-based cap selection (no API calls)."""
import math

VERSION = 'objective-data-v1'

def classify(request, metadata):
    """Never accepts outcomes/history/costs as classification inputs."""
    if request.get('metric') != 'macro_f1' or request.get('constraints'):
        raise ValueError('Unsupported metric/constraints; no calibrated group')
    n=metadata['n_features']; minority=metadata['minority_fraction']; missing=metadata['missing_fraction']
    if type(n) is not int or n<1 or not all(math.isfinite(x) and 0<=x<=1 for x in (minority,missing)):
        raise ValueError('Invalid metadata')
    data_group='structured' if (metadata['has_categorical'] or missing>0 or n>30 or minority<.2) else 'numeric'
    if request['objective']=='maximize': goal='maximize'
    elif request['objective']=='target':
        b=request.get('baseline_cv'); target=request.get('target_cv')
        if b is None: raise ValueError('A compatible supplied baseline is required by policy v1')
        if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in (b,target)) or not 0<=b<target<=1:
            raise ValueError('Require 0 <= baseline < target <= 1')
        pressure=(target-b)/(1-b)
        if pressure>.4+1e-12: raise ValueError('Requested improvement outside v1 calibration coverage')
        goal='target_modest' if pressure<=.10+1e-12 else 'target_stretch'
    else: raise ValueError('Unsupported objective')
    return goal+'__'+data_group


def replay_cap(results, decisions, calls, cap):
    """Replay a dollar guard; complete outcomes only, never uses future results.

Planner is not given the USD cap; ML horizon/prompt are identical across caps.
Unknown calls invalidate replay, rather than inventing a usable observation.
"""
    if any(c['status']!='response' for c in calls): return None
    accepted=set(); upper=0.; actual=0.
    for c in calls:
        if upper+c['reserved_usd']>cap+1e-12: break
        upper+=c['upper_cost_usd']; actual+=c['cost_usd']; accepted.add(c['response_id'])
    result_by_id={r['experiment_id']:r for r in results}
    eligible=[]; slots=[]
    for e in decisions:
        if e.get('status')!='executed': continue
        if e.get('source')!='system' and e.get('response_id') not in accepted: continue
        r=result_by_id.get(e.get('experiment_id'))
        if r is None: continue
        slots.append(r)
        if r['status']=='success': eligible.append(r)
    return {'best_cv':max((r['mean_cv_macro_f1'] for r in eligible),default=None),
            'successful_ml':len(eligible),'cost_usd':actual,'upper_cost_usd':upper,'allowed_calls':len(accepted)}


def meets_quality(best_cv, request, reference_cv, tolerance=.01):
    if best_cv is None:return False
    target=request['target_cv'] if request['objective']=='target' else reference_cv-tolerance
    return best_cv>=target


def select_cap(evidence, candidates, required_rate=.8):
    """No threshold passes -> no cap. Never silently choose the largest."""
    for cap in sorted(candidates):
        rows=[r for r in evidence if r['cap_usd']==cap]
        if rows and all(r['usable'] for r in rows) and sum(r['quality_met'] for r in rows)/len(rows)>=required_rate:
            return cap
    return None
