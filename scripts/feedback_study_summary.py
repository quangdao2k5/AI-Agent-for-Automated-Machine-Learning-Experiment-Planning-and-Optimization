"""Reader-facing numbers from the four sealed studies. No API or training."""
from pathlib import Path
from statistics import mean
from scripts.grounded_suite import read,require,sha
from scripts.feedback_threshold_guard import lock

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'artifacts'
SETS=['feedback_portfolio_confirmation','feedback_pair_selection','feedback_weighted','feedback_stack_validation']


def run():
    totals=[]
    for name in SETS:
        folder=ART/name
        a=read(folder/'audit.json')
        r=read(folder/'results.json')
        require(a['results_sha']==sha(folder/'results.json'),'Drift')
        require(r['selection_sha']==sha(folder/'selection_lock.json'),'Changed lock')
        totals.append(dict(study=name,usage=sum(row['usage'] for row in a['costs'].values()),
            charged=sum(row['charged'] for row in a['costs'].values()),scores={k:d['test'] for k,d in r['summary'].items()},
            results_sha=a['results_sha'],audit_sha=sha(folder/'audit.json')))
    current=ART/SETS[-1]
    rows=read(current/'results.json')['rows']
    cases=read(current/'audit.json')['cases']
    names=list(dict.fromkeys(r['dataset'] for r in rows))
    summaries={}
    for name in names+['PMLB','sklearn','all']:
        included=names[:8] if name=='PMLB' else names[8:] if name=='sklearn' else names if name=='all' else [name]
        summaries[name]={arm:mean(r['arms'][arm]['test'] for r in rows if r['dataset'] in included)
                         for arm in ('feedback','blind','studio','random','tpe','rule')}
    examples=[]
    for row,event in zip(rows,cases,strict=True):
        cid=row['case']
        feedback=read(current/cid/'feedback/selection.json')
        blind=read(current/cid/'blind/selection.json')
        f,b=row['arms']['feedback'],row['arms']['blind']
        examples.append(dict(case=cid,feedback=[t['plan']['choice'] for t in feedback['trace']],
            blind=[t['plan']['choice'] for t in blind['trace']],basis=feedback['trace'][1]['plan']['basis'],
            feedback_test=f['test'],blind_test=b['test'],fixed_feedback_swap=f['crossed'],fixed_blind_swap=b['crossed'],
            feedback_revised=event['feedback_revised'],confusion=event['confusion']['feedback']))
    combined=dict(studies=totals,usage=sum(t['usage'] for t in totals),charged=sum(t['charged'] for t in totals),
                  latest_test=summaries,examples=examples)
    lock(current/'study_summary.json',combined)
    print('Total USD',combined['usage'],combined['charged'])
    for name,r in summaries.items():
        print(name,' '.join(f'{value:.5f}' for value in r.values()))


if __name__=='__main__':
    run()
