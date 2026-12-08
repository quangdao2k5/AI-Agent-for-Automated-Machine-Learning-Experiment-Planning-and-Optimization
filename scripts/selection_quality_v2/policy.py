"""Six candidates: keep initialization, competitive score profiles and a second family.

Exact equality of fold-score vectors is a tie for shortlist priority, NOT proof
that configurations or their future predictions are equivalent. Prefer the first
observed representative of a tie; fill tied configs only after distinct profiles.
Six is an engineering allocation (12 additional three-fold runs), not a theorem.
"""
import json
from scripts.quality_v1.selection import shortlist as original_shortlist


def shortlist(history,limit=6):
    if limit<3:raise ValueError('Need room for incumbent, initial and another family')
    success=[r for r in history if r.status=='success']
    if not success:raise ValueError('No successful result')
    ranked=sorted(success,key=lambda r:-r.mean_cv_macro_f1)
    # Preserve all original three candidates; the change only adds alternatives.
    selected=original_shortlist(history,limit=3)
    def profile(r):
        return (r.config.model_id,json.dumps(r.cv_scores,sort_keys=True))
    for prefer_distinct in (True,False):
        for r in ranked:
            if len(selected)>=limit:return selected
            if r.config.signature() in {x.config.signature() for x in selected}:continue
            if prefer_distinct and profile(r) in {profile(x) for x in selected}:continue
            selected.append(r)
    return selected
