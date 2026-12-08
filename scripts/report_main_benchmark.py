"""Deterministic tables/figures from all committed benchmark runs, including failures."""
import csv
from collections import Counter
import json
import os
from pathlib import Path
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('MPLCONFIGDIR','/tmp/project3-main-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scripts import main_benchmark as b

LABELS={'random_search':'Random Search','optuna_tpe':'Optuna TPE','rule_based':'Theo luật',
        'llm_agent':'LLM có feedback','llm_no_feedback':'LLM không feedback'}
DATASETS={1063:'KC2',1464:'Blood Transfusion',1494:'QSAR biodegradation'}


def main():
    summary=b.read(b.BASE/'summary.json');plan=b.read(b.PLAN)
    if not summary['complete']:raise ValueError('Benchmark search/test not complete')
    rows=[];curves={};ledger=b.read_rows(b.BASE/'ledger.jsonl')
    for r in summary['runs']:
        folder=ROOT/r['folder'];results=[b.ExperimentResult.from_dict(v) for v in b.read_rows(folder/'results.jsonl')]
        decisions=b.read_rows(folder/'decisions.jsonl');calls=[c for c in ledger if c['session']==r['case_id']+':'+r['method']]
        latency=sum(e.get('latency_seconds',0) for e in decisions if e.get('response_id'))
        local_events=b.read(folder/'local_journal.json') if (folder/'local_journal.json').exists() else []
        row={**r,'cached_duplicate_tells':sum(e.get('status')=='cached_duplicate' for e in local_events),'objective':'maximize','target_met':None if r['target_cv'] is None else r['target_met'],'search_used_test':r['test_evaluated'],'test_attempted':r['final_status'] is not None,'test_evaluated':r['final_status']=='success','new_ml_attempts':len(results)-1,'new_ml_failures':sum(v.status!='success' for v in results[1:]),
             'ml_elapsed_seconds':sum(v.elapsed_seconds for v in results[1:]),
             'api_latency_seconds':latency,'api_calls':len(calls),
             'duplicate_rejections':sum(e.get('rejection_reason')=='Duplicate configuration' for e in decisions),
             'invalid_outputs':sum(e.get('status')=='invalid_output' for e in decisions)}
        rows.append(row)
        curves[(r['dataset'],r['seed'],r['method'])]=[b.get_best_so_far(results[:k]).mean_cv_macro_f1 for k in range(1,25)]
    from scripts.main_benchmark_recovery import dispositions
    infrastructure={r['session'] for r in dispositions()}
    paired=[]
    for comparator in ('random_search','optuna_tpe','rule_based','llm_no_feedback'):
        for metric in ('best_cv','test_macro_f1'):
            differences=[];missing=[]
            for cid in plan['case_ids']:
                a=next(r for r in rows if r['case_id']==cid and r['method']=='llm_agent')
                c=next(r for r in rows if r['case_id']==cid and r['method']==comparator)
                if a[metric] is None or c[metric] is None:missing.append(cid)
                else:differences.append({'case_id':cid,'delta':a[metric]-c[metric]})
            ds=[d['delta'] for d in differences]
            paired.append({'comparator':comparator,'metric':metric,'n':len(ds),'mean_delta':statistics.mean(ds) if ds else None,
                'wins':sum(d>1e-12 for d in ds),'ties':sum(abs(d)<=1e-12 for d in ds),'losses':sum(d< -1e-12 for d in ds),
                'per_case':differences,'missing_cases':missing})
            clean=[d['delta'] for d in differences if d['case_id']+':llm_agent' not in infrastructure and d['case_id']+':'+comparator not in infrastructure]
            paired[-1]['infrastructure_sensitivity']={'excluded_case_ids':[d['case_id'] for d in differences if d['case_id']+':llm_agent' in infrastructure or d['case_id']+':'+comparator in infrastructure],'n':len(clean),'mean_delta':statistics.mean(clean) if clean else None,'wins':sum(d>1e-12 for d in clean),'ties':sum(abs(d)<=1e-12 for d in clean),'losses':sum(d < -1e-12 for d in clean)}
    diagnostic=[]
    for base in (b.BASE,b.BASE/'local_tpe_v2'):
        for cid in plan['case_ids']:
            f=base/'sessions'/cid/'optuna_tpe'
            if (f/'summary.json').exists():diagnostic.append({'folder':str(f.relative_to(ROOT)),'new_ml_attempts':len(b.read_rows(f/'results.jsonl'))-1})
    b.write_json_atomic(b.BASE/'report_data.json',{'runs':rows,'paired':paired,'aggregates':summary['aggregates'],'diagnostic_tpe_runs_excluded_from_primary':diagnostic})
    fields=[k for k in rows[0] if k!='milestones']
    with (b.BASE/'results.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        writer.writerows({k:r[k] for k in fields} for r in rows)
    lines=['# Kết quả benchmark chính','', '45 phiên maximize; 3 dataset × 3 seed × 5 phương pháp. Tất cả run được giữ trong báo cáo, kể cả dừng sớm. Không có ngưỡng điểm cần đạt trong ma trận này; target_met là N/A, không phải thất bại. Sáu nhóm yêu cầu được đánh giá trong nghiên cứu ngân sách riêng.', '',
           'TPE dùng toàn bộ chín phiên local_tpe_v3 sau sửa feedback cache và giới hạn lấy mẫu trùng; không chọn phiên tốt hơn giữa hai bản. [Biên bản sửa](../../docs/MAIN_BENCHMARK_AMENDMENT_02.md).','', '## Điểm CV và test theo dataset','', '| Dataset | Phương pháp | CV mean ± sample std | Test mean ± sample std | Số test có kết quả / 3 |',
           '| --- | --- | ---: | ---: | ---: |']
    fmt=lambda x: 'Không có' if x['mean'] is None else f"{x['mean']:.6f} ± {x['std']:.6f}" if x['std'] is not None else f"{x['mean']:.6f} (n=1)"
    for a in summary['aggregates']:
        lines.append(f"| {DATASETS[a['dataset']]} | {LABELS[a['method']]} | {fmt(a['best_cv'])} | {fmt(a['test_macro_f1'])} | {a['test_macro_f1']['n']}/3 |")
    lines+=['','## So sánh ghép cặp với Agent có feedback','', '| Đối chứng | Chỉ số | Số cặp | Chênh lệch trung bình | Thắng / hòa / thua |', '| --- | --- | ---: | ---: | ---: |']
    for p in paired:
        delta='N/A' if p['mean_delta'] is None else f"{p['mean_delta']:+.6f}"
        lines.append(f"| {LABELS[p['comparator']]} | {p['metric']} | {p['n']} | {delta} | {p['wins']} / {p['ties']} / {p['losses']} |")
    lines+=['', 'Phiên gián đoạn API vẫn giữ incumbent trong bảng chính, không coi là lỗi reasoning. Bảng độ nhạy dưới đây bỏ cặp nếu một trong hai phiên của cặp đó gián đoạn hạ tầng; không bỏ phiên dừng do output LLM sai.','', '| Đối chứng | Chỉ số | Cặp không gián đoạn | Delta trung bình | Thắng / hòa / thua |','| --- | --- | ---: | ---: | ---: |']
    for p in paired:
        z=p['infrastructure_sensitivity'];delta='N/A' if z['mean_delta'] is None else f"{z['mean_delta']:+.6f}"
        lines.append(f"| {LABELS[p['comparator']]} | {p['metric']} | {z['n']} | {delta} | {z['wins']} / {z['ties']} / {z['losses']} |")
    lines+=['', 'Chênh lệch = Agent có feedback − đối chứng, ghép cùng dataset/seed. Chín split thuộc ba dataset, không coi là chín bài toán độc lập; không suy ra ý nghĩa thống kê phổ quát.', '',
            '## Chi phí và trạng thái','', '| Phương pháp | Phiên dừng sớm / 9 | ML mới thành công / đã chạy | API calls | USD usage / bảo thủ |', '| --- | ---: | ---: | ---: | ---: |']
    for m in plan['methods']:
        rr=[r for r in rows if r['method']==m]
        lines.append(f"| {LABELS[m]} | {sum(r['status']!='completed' for r in rr)}/9 | {sum(r['new_ml_successes'] for r in rr)}/{sum(r['new_ml_attempts'] for r in rr)} | {sum(r['api_calls'] for r in rr)} | {sum(r['known_usd'] for r in rr):.8f} / {sum(r['upper_usd'] for r in rr):.8f} |")
    lines += ['', '| Biến thể LLM | Đủ 24 kết quả | Dừng do trần | Gián đoạn hạ tầng | Dừng output lỗi |', '| --- | ---: | ---: | ---: | ---: |']
    for method in ('llm_agent','llm_no_feedback'):
        counts=Counter(r['status'] for r in rows if r['method']==method)
        lines.append(f"| {LABELS[method]} | {counts['completed']} | {counts['budget_exhausted']} | {counts['interrupted']} | {counts['invalid_output_stop']} |")
    lines += ['', f"TPE dùng lại {sum(r['cached_duplicate_tells'] for r in rows)} score cache đã đo; không tính cache là lần train mới. Ngoài primary, có {len(diagnostic)} phiên TPE chẩn đoán với {sum(r['new_ml_attempts'] for r in diagnostic)} lượt ML mới, không gọi API; giữ trong report_data.json và log gốc.", '',f"Chi mới: **{summary['new_known_usd']:.8f} USD usage / {summary['new_upper_usd']:.8f} USD bảo thủ**. Tổng bảo thủ cả đợt: **{summary['study_upper_usd']:.8f}/5 USD**; còn **{summary['remaining_usd']:.8f} USD**.",
              '', 'Phí API là quy đổi theo giá khóa, không phải đối soát hóa đơn. Cột thời gian trong CSV ghi tổng thời gian ML mới và tổng latency API có đo; không giả là tổng wall time, không cộng lại thời gian train LR khởi tạo đã tái sử dụng.', '',
              '## Từng phiên để mở minh chứng','', '| Case | Phương pháp | Trạng thái | Số kết quả ML | Best CV | Test | Minh chứng |', '| --- | --- | --- | ---: | ---: | ---: | --- |']
    for r in rows:
        folder=Path(os.path.relpath(ROOT/r['folder'],b.BASE));test='N/A' if r['test_macro_f1'] is None else f"{r['test_macro_f1']:.6f}"
        evidence=f"[CV]({folder}/results.jsonl), [test]({folder}/final_evaluation.json)"
        evidence+=f", [quyết định]({folder}/decisions.jsonl)" if r['method'].startswith('llm') else f", [journal]({folder}/local_journal.json)"
        lines.append(f"| {r['case_id']} | {LABELS[r['method']]} | {r['status']} | {r['ml_results']} | {r['best_cv']:.6f} | {test} | {evidence} |")
    lines+=['','## Đường cong CV','', '![Best-so-far](cv_curves.png)','', 'Trung bình trên ba seed, vùng mờ là sample std. Run dừng sớm giữ nguyên incumbent ở lượt sau; xem số lượt thực chạy trong bảng. Không tuyên bố các đường đã dùng cùng số fit hoặc cùng thời gian thực tế.', '',
            '[CSV đầy đủ](results.csv) · [Số liệu và chênh lệch từng cặp](report_data.json) · [Audit](verification.json) · [Mẫu reasoning cố định](reasoning_samples.json)']
    (b.BASE/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    fig,axes=plt.subplots(1,3,figsize=(15,4.5),constrained_layout=True)
    english=['Random','TPE','Rule based','LLM feedback','LLM no feedback']
    colors=['#64748b','#d97706','#9333ea','#2563eb','#059669']
    for ax,did in zip(axes,plan['datasets']):
        for method,label,color in zip(plan['methods'],english,colors):
            ys=[curves[(f'openml_{did}',seed,method)] for seed in plan['seeds']]
            mean=[statistics.mean(x) for x in zip(*ys)];std=[statistics.stdev(x) for x in zip(*ys)]
            ax.plot(range(1,25),mean,label=label,color=color)
            ax.fill_between(range(1,25),[a-s for a,s in zip(mean,std)],[a+s for a,s in zip(mean,std)],color=color,alpha=.09)
        ax.set_title(DATASETS[did]);ax.set_xlabel('ML result slots (early stops carried forward)')
        ax.set_ylabel('Best development CV macro-F1');ax.set_xticks([1,5,10,15,20,24]);ax.grid(alpha=.2)
    fig.legend(*axes[0].get_legend_handles_labels(),loc='outside lower center',ncol=5,frameon=False)
    fig.savefig(b.BASE/'cv_curves.png',dpi=160);plt.close(fig)


if __name__=='__main__':
    from scripts.main_benchmark_recovery import reporting_mode
    reporting_mode()
    main()
