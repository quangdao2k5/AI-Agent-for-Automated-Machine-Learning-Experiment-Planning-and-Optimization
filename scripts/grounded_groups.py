"""Input-only six-group partition. Boundaries learned from calibration requests, not costs."""
import math
from collections import defaultdict
from statistics import median

VERSION = 'grounded-objective-data-v1'
GROUPS = tuple(f'{goal}__{data}' for goal in ('target_lower_gap', 'target_higher_gap', 'maximize')
               for data in ('numeric', 'structured'))
REQUEST_FIELDS = {'request_id','role','dataset','seed','objective','metric','baseline_cv','target_cv'}
META_FIELDS = {'n_samples','n_features','minority_fraction','missing_fraction','has_categorical'}


def data_profile(metadata):
    if set(metadata)-META_FIELDS or metadata.get('has_categorical') is not False:
        raise ValueError('Unsupported metadata/categorical scope')
    n = metadata.get('n_features')
    minority, missing = metadata.get('minority_fraction'), metadata.get('missing_fraction')
    if type(n) is not int or n < 1 or not all(type(x) in (int, float) and math.isfinite(x)
                                             for x in (minority, missing)):
        raise ValueError('Invalid metadata')
    if not 0 < minority <= .5 or not 0 <= missing <= 1:
        raise ValueError('Invalid minority/missing fraction')
    if 'n_samples' in metadata and (type(metadata['n_samples']) is not int or metadata['n_samples']<1):
        raise ValueError('Invalid sample count')
    return 'structured' if missing > 0 or n > 30 or minority < .2 else 'numeric'


def relative_gap(request):
    if set(request)-REQUEST_FIELDS or request.get('metric') != 'mean_cv_macro_f1':
        raise ValueError('Unsupported fields or metric')
    b = request.get('baseline_cv')
    if type(b) not in (float, int) or not math.isfinite(b) or not 0 <= b <= 1:
        raise ValueError('Require a measured compatible baseline')
    if request.get('objective') == 'maximize':
        if 'target_cv' in request:
            raise ValueError('Maximize must not carry a target')
        return None
    if request.get('objective') != 'reach_target':
        raise ValueError('Unsupported objective')
    t = request.get('target_cv')
    if type(t) not in (float, int) or not math.isfinite(t) or not b < t <= 1:
        raise ValueError('Require baseline < target <= 1')
    return (t-b)/(1-b)


def fit_boundaries(entries):
    """One dataset contributes one median, regardless of its number of requests."""
    per_dataset = defaultdict(list)
    seen = set()
    for entry in entries:
        r, m = entry['request'], entry['metadata']
        if r.get('role') != 'calibration':
            raise ValueError('Validation requests must not fit boundaries')
        profile = data_profile(m)
        gap = relative_gap(r)
        if gap is None:
            continue
        key = (r['dataset'],r['seed'],r['target_cv'])
        if key in seen:
            raise ValueError('Repeated target cannot reweight calibration')
        seen.add(key)
        per_dataset[profile,r['dataset']].append(gap)
    medians = {p:{d:median(v) for (profile,d),v in per_dataset.items() if profile==p}
               for p in ('numeric','structured')}
    if any(len(v)<2 for v in medians.values()):
        raise ValueError('Need at least two calibration datasets with targets in each data profile')
    return {'version':VERSION, 'method':'median_of_dataset_medians_on_calibration_requests',
            'dataset_medians':medians, 'boundaries':{p:median(list(v.values())) for p,v in medians.items()}}


def classify(request, metadata, partition):
    if partition.get('version') != VERSION:
        raise ValueError('Unsupported partition version')
    profile = data_profile(metadata)
    gap = relative_gap(request)
    if gap is None:
        goal = 'maximize'
    else:
        cut = partition['boundaries'][profile]
        if type(cut) not in (int,float) or not math.isfinite(cut) or not 0<cut<1:
            raise ValueError('Invalid learned boundary')
        goal = 'target_lower_gap' if gap <= cut else 'target_higher_gap'
    return goal+'__'+profile
