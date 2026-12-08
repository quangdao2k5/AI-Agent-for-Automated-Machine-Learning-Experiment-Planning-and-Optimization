"""Plot measured, admitted prefixes only; never extrapolate after stopping."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scripts.select_llm import BASE, PLAN, read, read_rows, spend


def main():
    report=read(BASE/'analysis.json'); plan=read(PLAN)
    if not report['complete']:raise ValueError('Wait for completed comparisons')
    fig,axes=plt.subplots(2,3,figsize=(15,8),constrained_layout=True)
    labels={'reference':'GPT-5 mini (replayed prefix)','nano':'GPT-5.4 nano','mini41':'GPT-4.1 mini'}
    titles=['MAGIC - target / lower gap A','Phoneme - target / higher gap A',
            'Breast-w - target / lower gap B','Madelon - target / higher gap B',
            'Diabetes - maximize A','Breast-w - maximize B']
    colors={'reference':'#2563eb','nano':'#d97706','mini41':'#059669'}
    for ax,cid,title in zip(axes.flat,plan['case_ids'],titles):
        cases=[r for r in report['cases'] if r['case_id']==cid]
        for row in cases:
            model=row['model'];folder=ROOT/row['folder']
            lp=ROOT/plan['reference_dir']/'ledger.jsonl' if model=='reference' else BASE/'ledger.jsonl'
            sid=cid if model=='reference' else model+':'+cid
            calls=[r for r in read_rows(lp) if r['session']==sid][:row['calls']]
            decisions={r.get('response_id'):r for r in read_rows(folder/'decisions.jsonl') if r.get('response_id')}
            results={r['experiment_id']:r for r in read_rows(folder/'results.jsonl')}
            xs=[0];ys=[row['baseline_cv']]
            for i,call in enumerate(calls,1):
                e=decisions.get(call.get('response_id'),{})
                r=results.get(e.get('experiment_id'),{}) if e.get('status')=='executed' else {}
                ys.append(max(ys[-1],r['mean_cv_macro_f1']) if r.get('status')=='success' else ys[-1])
                xs.append(float(spend(calls[:i])))
            ax.step(xs,ys,where='post',label=labels[model],color=colors[model],linewidth=1.8)
            ax.scatter(xs[-1],ys[-1],s=25,color=colors[model])
        target=cases[0]['target_cv']
        if target is not None:ax.axhline(target,color='#64748b',linestyle='--',linewidth=1,label='Target')
        cap=cases[0]['cap_usd'];ax.set_xlim(0,cap)
        ax.set_title(title+f' | cap ${cap:.2f}',fontsize=10)
        ax.set_xlabel('Conservative API cost (USD)');ax.set_ylabel('Best development CV macro-F1')
        ax.grid(alpha=.2)
    handles,names=axes.flat[0].get_legend_handles_labels()
    fig.legend(handles,names,loc='outside lower center',ncol=4,frameon=False)
    fig.suptitle('LLM screening under fixed case caps - same Agent, ML space and folds',fontsize=14)
    fig.savefig(BASE/'cost_quality.png',dpi=160)
    plt.close(fig)


if __name__=='__main__':main()
