"""Reuse exact three-fold measurements, then aggregate nine folds without test access."""
import hashlib,json,fcntl,time
from pathlib import Path
from dataclasses import replace
import numpy as np
from scripts.grounded_suite import read,sha,validate_result_context
from scripts.matched_v1.data import ROOT,BASE as OLD
from scripts.planning_v6.decision import key
from src.schemas import ExperimentResult
from src.runner import run_experiment
from src.storage import write_json_atomic
V6=ROOT/'artifacts/planning_v6_development'
SELECTION=ROOT/'artifacts/selection_quality_v2_development'
BASE=ROOT/'artifacts/planning_v7_development'


def aggregate(config,parts,elapsed):
    if len(parts)!=3:raise ValueError('Exactly three CV repetitions required')
    if any(p.status!='success' for p in parts):
        return ExperimentResult(config.experiment_id,config,'error',elapsed_seconds=elapsed,
                  failure_stage='repeated_cv',error_message='At least one required CV repetition failed')
    cv={k:[x for p in parts for x in p.cv_scores[k]] for k in parts[0].cv_scores}
    train={k:[x for p in parts for x in p.train_scores[k]] for k in parts[0].train_scores}
    if any(len(v)!=9 for v in [*cv.values(),*train.values()]):raise ValueError('Expected nine fold values')
    return ExperimentResult(config.experiment_id,config,'success',elapsed_seconds=elapsed,
        cv_scores=cv,train_scores=train,mean_cv_macro_f1=float(np.mean(cv['macro_f1'])),
        std_cv_macro_f1=float(np.std(cv['macro_f1'])),mean_train_macro_f1=float(np.mean(train['macro_f1'])),
        mean_cv_balanced_accuracy=float(np.mean(cv['balanced_accuracy'])),
        confusion_matrices=[cm for p in parts for cm in p.confusion_matrices])


class RepeatedExecutor:
    def __init__(self,case,b):
        self.case,self.b=case,b;self.cached_search={}
        for root in (OLD,V6):
            for path in sorted((root/'sessions'/case['case_id']).rglob('state.json')):
                state=read(path)
                for row in state['results']:
                    r=ExperimentResult.from_dict(row)
                    if r.status=='success':self.cached_search.setdefault(key(r.config,b['metadata']),(row,path,r.experiment_id))
        self.foldsets={'search42':case['split']['cv_folds'],**case['confirmation_folds']}

    def measure(self,config,tag,folds):
        digest=hashlib.sha256(key(config,self.b['metadata']).encode()).hexdigest()
        path=BASE/'cache'/self.case['case_id']/f'{digest}_{tag}.json';path.parent.mkdir(parents=True,exist_ok=True)
        with path.with_suffix('.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if not path.exists():
                found=None
                if tag=='search42':found=self.cached_search.get(key(config,self.b['metadata']))
                else:
                    for root,directory in ((SELECTION,'measurements'),(V6,'confirmation'),(OLD,'confirmation')):
                        p=root/directory/self.case['case_id']/f'{digest}_{tag}.json'
                        if p.exists():found=(read(p),p,None);break
                if found:
                    raw,origin,eid=found
                    validate_result_context(raw,self.case['data_id'],self.case['seed'],{'cv_folds':folds})
                    if key(ExperimentResult.from_dict(raw).config,self.b['metadata'])!=key(config,self.b['metadata']):raise ValueError('Reused config differs')
                    provenance={'reused_from':str(origin.relative_to(ROOT)),'sha256':sha(origin),'experiment_id':eid}
                else:
                    marker=path.with_suffix('.started')
                    if marker.exists():raise ValueError('Interrupted CPU repetition; manual inspection required')
                    marker.write_text('CPU started')
                    cfg=replace(config,experiment_id=f'repeated_{digest[:12]}_{tag}')
                    raw=run_experiment(cfg,self.b['X'],self.b['y'],[(np.array(tr),np.array(va)) for tr,va in folds],list(self.b['X'].columns),[],timeout=120).to_dict()
                    provenance={'new_cpu_fit':True}
                write_json_atomic(path,raw);write_json_atomic(path.with_suffix('.provenance.json'),provenance)
            raw=read(path)
            if raw['status']=='success':validate_result_context(raw,self.case['data_id'],self.case['seed'],{'cv_folds':folds})
            return ExperimentResult.from_dict(raw)

    def __call__(self,config,*args,**kwargs):
        start=time.perf_counter()
        parts=[self.measure(config,tag,folds) for tag,folds in self.foldsets.items()]
        return aggregate(config,parts,time.perf_counter()-start)
