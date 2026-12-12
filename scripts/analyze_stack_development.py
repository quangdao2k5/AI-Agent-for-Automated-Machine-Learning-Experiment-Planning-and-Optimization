"""Post-hoc, leave-one-task-out choice among the development grid. No API."""
from collections import defaultdict
from statistics import mean
from scripts import screen_feedback_stack as screen
from scripts.audit_paired_choice import compare
from scripts.grounded_suite import read,require
from scripts.feedback_threshold_guard import lock

CHOSEN='last_variants_10.0_0.5'


def run():
    grid=read(screen.OUT/'screen.json')
    rows=[]
    for study in screen.STUDIES:
        rows.extend(read(study.OUT/'results.json')['rows'])
    require(len(rows)==len(grid['cases'])==78,'Incomplete grid')
    def value(r,method,arm):
        return grid['cases'][r['case']][arm][method] if arm!='studio' else r['arms'][arm]['test']
    tasks=sorted({r['dataset'] for r in rows})
    require(len(tasks)==26,'Duplicate dataset')
    choices={}
    for task in tasks:
        def strength(m):
            return min(mean(value(r,m,'feedback')-value(r,m,a) for r in rows if r['dataset']!=task)
                       for a in ('studio','blind'))
        choices[task]=max(grid['summary'],key=strength)
    def report(method):
        result=[]
        for r in rows:
            m=method or choices[r['dataset']]
            result.append(dict(case=r['case'],dataset=r['dataset'],arms={
                a:dict(test=value(r,m,a)) for a in ('feedback','studio','blind')}))
        return dict(summary={a:mean(r['arms'][a]['test'] for r in result) for a in result[0]['arms']},
                    comparisons={a:compare(result,a) for a in ('blind','studio')},rows=result)
    fixed=report(CHOSEN)
    nested=report(None)
    lock(screen.OUT/'comparison.json',dict(method=CHOSEN,number_screened=len(grid['summary']),
        development=fixed,choice_without_task=choices,leave_one_task_out=nested))
    print(fixed['summary'],nested['summary'],list(set(choices.values())))
    for mode in (fixed,nested):
        for a,d in mode['comparisons'].items():
            print(a,d['delta'],d['positive'],d['wins'],d['ties'],d['losses'],d['sign_flip_two_sided'])


if __name__=='__main__':
    run()
