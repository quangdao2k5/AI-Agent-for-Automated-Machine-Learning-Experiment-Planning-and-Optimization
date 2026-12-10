"""Recompute all paired scores from saved predictions and trace the last eight choices."""
from statistics import mean

import numpy as np
from sklearn.metrics import f1_score

from scripts import study_feedback_plan_revision as study


def audit():
    base, root = study.base, study.OUT
    results = base.read(root/'results.json')
    base.require(results['selection_sha']==base.sha(root/'selection_lock.json'), 'Selection lock mismatch')
    base.verify_hashes(root,base.read(root/'selection_lock.json')['files'])
    original = {r['id']:r['methods']['blind'] for r in base.read(base.OUT/'results.json')['results']}
    expanded = {r['case']:r['expanded'] for r in base.read(study.screen.DEST/'results.json')['rows']}
    extra_menu = base.read(study.screen.DEST/'protocol.json')['extras']
    rows = []
    for row in results['rows']:
        cid = row['case']
        methods = row['arms']
        saved = base.read(root/cid/'predictions.json')
        for m in methods.values():
            scores = np.array(saved['scores'][m['winner']])
            measured = f1_score(saved['labels'],scores>=m['cutoff'],average='macro')
            base.require(abs(measured-m['validation'])<1e-12,'Saved predictions disagree')
        reference = methods['original']
        base.require(reference['winner']==original[cid]['winner'] and
                     reference['validation']==original[cid]['validation'], 'Common draft differs from study 080')
        extra_ids = {a['id'] for a in extra_menu[cid]}
        plans = {}
        for arm in study.ARMS:
            m = methods[arm]
            response = base.read(root/cid/arm/f'{study.STAGE}.json')
            added = sorted(set(m['actions'])-set(reference['actions']))
            base.require(m['actions'][:16]==reference['actions'][:16] and len(added)==m['changes'],
                         'Common prefix or number of changes differs')
            plans[arm] = dict(added=added, winner=m['winner'], winner_changed=m['winner']!=reference['winner'],
                              best_cv_change=m['cv']-reference['cv'], validation_change=m['validation']-reference['validation'],
                              added_from_extra_menu=sum(a in extra_ids for a in added),
                              evidence_id=(response['accepted'] or {}).get('evidence_id'))
        rows.append(dict(case=cid,dataset=row['dataset'],methods=plans,
                         possible_cv_gain=expanded[cid]['cv']-reference['cv'],
                         validation_delta_if_best_cv=expanded[cid]['validation']-reference['validation']))
    stats = {}
    for arm in study.ARMS:
        traces = [r['methods'][arm] for r in rows]
        stats[arm] = dict(changed_plan=sum(bool(t['added']) for t in traces),total_replacements=sum(len(t['added']) for t in traces),
                          changed_winner=sum(t['winner_changed'] for t in traces),
                          extra_actions=sum(t['added_from_extra_menu'] for t in traces),
                          validation_vs_original=mean(t['validation_change'] for t in traces))
    expected = stats['feedback']['validation_vs_original']-stats['blind']['validation_vs_original']
    base.require(abs(expected-results['summary']['mean_delta'])<1e-12, 'Paired mean differs')
    base.write_json_atomic(root/'audit.json',dict(rows=rows,by_arm=stats,
                                   mean_available_cv_gain=mean(r['possible_cv_gain'] for r in rows),
                                   cases_with_higher_cv_available=sum(r['possible_cv_gain']>1e-12 for r in rows),
                                   validation_delta_if_best_cv=mean(r['validation_delta_if_best_cv'] for r in rows),
                                   scores_checked=len(rows)*3, results_sha=base.sha(root/'results.json')))
    print(stats)


if __name__ == '__main__':
    audit()
