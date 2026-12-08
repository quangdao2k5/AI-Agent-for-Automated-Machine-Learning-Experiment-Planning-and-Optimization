import json
from scripts.planning_v6.decision import build_request as menu_request,validate_response
from scripts.planning_v7.decision import rounded

SYSTEM='''Repair a stopped ML planning session by selecting ONE candidate_id from
the supplied validated, nonduplicate menu. The original configurations and scores
remain unchanged. Scores are mean macro-F1 over three repeated three-fold CV
partitions (nine folds); the final evaluator keeps the best observed mean.
Use measured feedback if present to compare competitive families, class weighting,
regularization and fold variability. If feedback is null, outcomes are unknown;
never invent prior success. basis_ids cite only supplied tried configurations.
Give one brief sentence for hypothesis, rationale, expected_outcome, reflection
on the latest supplied outcome (or unknown), and conditional next_plan. Distinguish
hypotheses from measured facts; repeated equal scores are not proof of new gains.
Do not request test labels, new folds/seed or choices outside the menu. There is
no extra ML allowance or budget: only the remaining original slots and dollars.
'''


def build_request(history,metadata,*,feedback,previous_plans=(),validation_errors=()):
    messages,schema,ctx=menu_request(history,metadata,feedback=feedback,previous_plans=previous_plans,validation_errors=validation_errors)
    ctx['experiment_feedback']=rounded(ctx['experiment_feedback'])
    ctx['score_protocol']='nine folds from three repeats; context metrics rounded to 6 decimals'
    messages=[{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(ctx,separators=(',',':'),ensure_ascii=False,allow_nan=False)}]
    return messages,schema,ctx
