"""Primary matrix: all corrected TPE runs, all original runs of the other methods."""
import json
from pathlib import Path
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import main_benchmark as b
from scripts.main_benchmark_tpe_cached import primary_folder


def main():
    plan=b.read(b.PLAN);ledger=b.read_rows(b.BASE/'ledger.jsonl');rows=[]
    for cid in plan['case_ids']:
        for method in plan['methods']:
            folder=primary_folder(cid,method)
            if not (folder/'summary.json').exists():continue
            result=b.read(folder/'summary.json');history=[b.ExperimentResult.from_dict(x) for x in b.read_rows(folder/'results.jsonl')]
            req=b.read(folder/'session.json')['contract']['case']['request']
            calls=[c for c in ledger if c['session']==cid+':'+method]
            final=b.read(folder/'final_evaluation.json') if (folder/'final_evaluation.json').exists() else {}
            rows.append({**result,'method':method,'dataset':req['dataset'],'seed':req['seed'],'baseline_cv':req['baseline_cv'],
                'known_usd':float(b.spend(calls,False)),'upper_usd':float(b.spend(calls)),
                'new_ml_successes':sum(r.status=='success' for r in history[1:]),
                'test_macro_f1':final.get('test_macro_f1'),'final_status':final.get('status'),
                'milestones':{str(k):b.get_best_so_far(history[:k]).mean_cv_macro_f1 for k in plan['milestones']},
                'folder':str(folder.relative_to(ROOT))})
    aggregates=[]
    for did in plan['datasets']:
        for method in plan['methods']:
            rr=[r for r in rows if r['dataset']==f'openml_{did}' and r['method']==method]
            a={'dataset':did,'method':method,'n':len(rr)}
            for key in ('best_cv','test_macro_f1'):
                values=[r[key] for r in rr if r[key] is not None]
                a[key]={'n':len(values),'mean':statistics.mean(values) if values else None,
                        'std':statistics.stdev(values) if len(values)>1 else None}
            aggregates.append(a)
    total=b.prior_spend(ROOT,plan)+b.spend(ledger)
    out={'primary_tpe_revision':'local_tpe_v3','runs':rows,'aggregates':aggregates,
         'new_known_usd':float(b.spend(ledger,False)),'new_upper_usd':float(b.spend(ledger)),
         'study_upper_usd':float(total),'remaining_usd':float(b.amount(5)-total),
         'complete':len(rows)==45 and all(r['status'] in b.TERMINAL and r['final_status'] is not None for r in rows)}
    b.write_json_atomic(b.BASE/'summary.json',out)
    print(json.dumps({k:v for k,v in out.items() if k not in ('runs','aggregates')},indent=2))


if __name__=='__main__':
    from scripts.main_benchmark_recovery import reporting_mode
    reporting_mode();main()
