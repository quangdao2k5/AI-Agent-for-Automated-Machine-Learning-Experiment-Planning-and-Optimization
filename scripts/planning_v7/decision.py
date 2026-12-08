import json
from copy import deepcopy
from scripts.matched_v2.decision import build_request as boundary_request
from scripts.matched_v1.decision import validate_shape
from scripts.policy_json_adapter import canonical_hyperparameters
from scripts.planning_v6.decision import key
from src.registry import get_registry
from src.schemas import ExperimentConfig,PreprocessingConfig
from src.validator import validate_config,normalize_config

SYSTEM='''Plan the next ML experiment to maximize mean development macro-F1 over
THREE repeated three-fold CV partitions (nine folds). All methods use these same
partitions. First cover all eight model families, then refine competitive ones.
After three consecutive trials of one family, try another family once. Respect
registry bounds and avoid equivalent tried configurations. The full permitted
configuration schema is supplied; there is no sampled candidate menu.
If experiment_feedback is present, compare families using observed repeat means,
train-CV gaps, class recalls and plateau summaries. Fold/repeat variation is NOT
a confidence interval or proof of statistical significance. Identical score
vectors after several changes indicate no observed benefit, not proof that the
pipelines are identical. Prefer a more informative change or competitive family
instead of repeatedly tweaking insensitive parameters. Compare class weighting
within a family; do not transfer a weighting effect as an established fact.
If feedback is null, no outcomes are known: never claim prior success or score
improvements. Choose using metadata/configuration history and conditional plans.
Cite 1-3 basis_ids from supplied tried configurations. Python binds their actual
observations and the latest trial ID; do not copy numerical metrics into fields.
Provide one brief sentence per text field: grounded reason, testable hypothesis,
expected observation, reflection on latest supplied result (or say unknown), and
conditional next plan. Distinguish assumptions from facts. Do not request test
labels, new folds/seeds or actions outside the registry. Final configuration is
the best repeated-CV result; a separate audit evaluates it after selection locks.
'''


def rounded(x):
    if type(x) is float:return round(x,6)
    if isinstance(x,list):return [rounded(v) for v in x]
    if isinstance(x,dict):return {k:rounded(v) for k,v in x.items()}
    return x


def summary(history):
    successful=[r for r in history if r.status=='success']
    if not successful:return {'models':[],'incumbent':None}
    best=max(successful,key=lambda r:r.mean_cv_macro_f1);models=[]
    for model in sorted({r.config.model_id for r in history}):
        rs=[r for r in successful if r.config.model_id==model]
        if not rs:continue
        winner=max(rs,key=lambda r:r.mean_cv_macro_f1)
        cm=winner.confusion_matrices or []
        tn,fp,fn,tp=[sum(c[i][j] for c in cm) for i,j in ((0,0),(0,1),(1,0),(1,1))]
        models.append({'model':model,'best_id':winner.experiment_id,'best_mean':winner.mean_cv_macro_f1,
                       'train_cv_gap':winner.mean_train_macro_f1-winner.mean_cv_macro_f1,
                       'class_recall':[tn/max(1,tn+fp),tp/max(1,tp+fn)],'trials':len(rs),
                       'distinct_fold_score_vectors':len({json.dumps(r.cv_scores,sort_keys=True) for r in rs})})
    return {'incumbent':best.experiment_id,'models':sorted(models,key=lambda m:-m['best_mean']),
            'slots_since_best':len(history)-1-history.index(best)}


def build_request(history,metadata,*,feedback,previous_plans=(),validation_errors=()):
    _,base,ctx=boundary_request(history,metadata,feedback=feedback,previous_plans=(),validation_errors=validation_errors)
    props={k:{'type':'string'} for k in ('hypothesis','rationale','expected_outcome','reflection','next_plan')}
    props['config']=deepcopy(base['properties']['config'])
    if not ctx['untried_models'] and len(history)>=3 and len({r.config.model_id for r in history[-3:]})==1:
        props['config']['anyOf']=[b for b in props['config']['anyOf'] if b['properties']['model_id']['enum'][0]!=history[-1].config.model_id]
    props['basis_ids']={'type':'array','minItems':1,'maxItems':3,'items':{'type':'string','enum':[r.experiment_id for r in history]}}
    schema={'type':'object','properties':props,'required':list(props),'additionalProperties':False}
    ctx['previous_plans']=deepcopy(list(previous_plans)[-2:]);ctx['score_protocol']='mean of 3 repeated 3-fold CV partitions; context metrics rounded to 6 decimals'
    ctx['feedback_summary']=summary(history) if feedback else None
    if feedback:
        for item,r in zip(ctx['experiment_feedback'],history):
            values=r.cv_scores['macro_f1'] if r.cv_scores else []
            item['repeat_means']=[sum(values[i:i+3])/3 for i in range(0,len(values),3)]
    ctx['experiment_feedback']=rounded(ctx['experiment_feedback'])
    ctx['feedback_summary']=rounded(ctx['feedback_summary'])
    messages=[{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(ctx,separators=(',',':'),ensure_ascii=False,allow_nan=False)}]
    return messages,schema,ctx


def validate_response(raw,schema,supplied,history,*,dataset,seed,experiment_id):
    d=json.loads(raw);validate_shape(d,schema);reg=get_registry();c=d['config']
    cfg=ExperimentConfig(c['model_id'],canonical_hyperparameters(c['model_id'],c['hyperparameters'],reg),PreprocessingConfig(**c['preprocessing']),c['class_weight'],dataset,seed,experiment_id)
    v=validate_config(cfg,reg)
    if not v.is_valid:raise ValueError('; '.join(v.errors))
    cfg=normalize_config(cfg,reg)
    if key(cfg,supplied['dataset']) in {key(r.config,supplied['dataset']) for r in history}:raise ValueError('Equivalent configuration already tried; change an effective setting')
    records={r['experiment_id']:r for r in supplied['experiment_feedback'] or []}
    tried={r['experiment_id']:r for r in supplied['tried']}
    return cfg,d,{'basis':[{'tried':tried[i],'measurement':records.get(i)} for i in d['basis_ids']],
                 'latest_experiment_id':supplied['latest_experiment_id'],'free_text_verified':False}
