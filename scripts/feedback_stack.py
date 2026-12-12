"""Two adaptive searches. Train a compact logistic stack on the second shortlist."""
from math import sqrt
import numpy as np
from sklearn.linear_model import LogisticRegression

from scripts import feedback_pair_choice as batch
from scripts import feedback_portfolio as pool
from scripts.grounded_suite import require


def fit_combiner(members, oof, labels):
    """A column for each selected variant. No row receives its own in-sample score."""
    values=np.column_stack([oof[k].mean(axis=0) for k in members])
    require(values.shape==(len(labels),len(members)) and np.isfinite(values).all(),'Invalid OOF matrix')
    model=LogisticRegression(C=10.,max_iter=2000).fit(values,labels)
    p=float(np.mean(labels))
    cutoff=sqrt(p)/(sqrt(p)+sqrt(1-p))
    return dict(members=members,coef=model.coef_[0].tolist(),intercept=float(model.intercept_[0]),
                prevalence=p,cutoff=cutoff)


def plan(actions,profile,measure,visible,decide):
    points={k:measure(k) for k in list(actions)[:8]}
    codes=pool.family_codes(actions)
    trace=[]
    previous=None
    for count in (8,16):
        messages,schema=batch.request(actions,points,profile,previous,visible)
        messages[0]['content']+=(' The four families selected after 16 will be used for the final prediction. '
            'All their tested variants enter a regularized logistic regression on out-of-fold scores. '
            'Keep the strongest families and consider complementary mistakes. '
            'When observations are hidden choose the best broad ensemble using your priors.')
        current=decide(count,messages,schema)
        families=[codes[c] for c in current['choice']]
        pending=pool.pending_by_family(actions,points)
        trial_ids=[pending[c][i] for i in (0,1) for c in current['choice']]
        require(len(set(trial_ids))==8 and not set(trial_ids).intersection(points),'Invalid batch')
        before=max(p['values']['macro_f1'] for p in points.values())
        points.update({k:measure(k) for k in trial_ids})
        trace.append(dict(after=count,plan=current,families=families,batch=trial_ids,prior_best=before,
                          batch_best=max(points[k]['values']['macro_f1'] for k in trial_ids)))
        previous=current
    return dict(trial_ids=list(points),trace=trace)
