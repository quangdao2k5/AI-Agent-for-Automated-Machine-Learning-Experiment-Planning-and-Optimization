"""Publish explicit qualitative ratings without conflating them with automatic checks."""
import json
import os
from pathlib import Path
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import main_benchmark as b

KEYS={'grounding':'Dùng căn cứ','hypothesis':'Giả thuyết ML','intent_config':'Ý định và cấu hình',
      'feedback':'Cập nhật feedback','search_allocation':'Phân bổ lượt'}


def main():
    samples=b.read(b.BASE/'reasoning_samples.json');reviews=b.read(b.BASE/'rubric_reviews.json')
    by_id={s['sample_id']:s for s in samples};ratings={r['sample_id']:r for r in reviews}
    if len(ratings)!=len(reviews) or set(ratings)!=set(by_id):raise ValueError('Missing/extra/duplicate rubric reviews')
    for sid,r in ratings.items():
        if set(r['scores'])!=set(KEYS) or set(r['reasons'])!=set(KEYS):raise ValueError('Incomplete rubric')
        for key,score in r['scores'].items():
            if score is None:
                if key!='feedback' or (by_id[sid]['method']!='llm_no_feedback' and by_id[sid]['slot']!=2):raise ValueError('Unexpected N/A')
            elif type(score) is not int or score not in (0,1,2):raise ValueError('Invalid rubric score')
            if not r['reasons'][key]:raise ValueError('Missing rating rationale')
    aggregate=[]
    for method in ('llm_agent','llm_no_feedback'):
        for key in KEYS:
            rr=[r['scores'][key] for sid,r in ratings.items() if by_id[sid]['method']==method]
            values=[v for v in rr if v is not None]
            aggregate.append({'method':method,'criterion':key,'n':len(values),'not_applicable':len(rr)-len(values),
                              'mean':statistics.mean(values) if values else None})
    b.write_json_atomic(b.BASE/'rubric_summary.json',{'ratings_source':'AI-assisted qualitative reading, no independent human adjudication',
        'outcomes_visible':True,'not_a_measure_of_internal_chain_of_thought':True,'aggregates':aggregate,'sample_count':len(samples)})
    lines=['# Phân tích reasoning theo rubric','',
        '**Người đánh giá:** trợ lý AI đọc từng mẫu và ghi nhận xét; chưa có chấm độc lập của sinh viên/giảng viên hoặc độ đồng thuận giữa người chấm. Điểm mang tính định tính hỗ trợ rà soát, không phải ground truth khách quan.', '',
        'Mẫu lấy đúng lượt 2/10/20 và lượt đầu sau không cải thiện/lỗi ML nếu có. Người đọc đã thấy outcome và quyết định tiếp theo; điểm xét tính hợp lý của lập luận/cấu hình, không tự tăng khi CV tăng. Khởi tạo chưa có plan trước và biến thể không feedback ghi N/A cho cập nhật feedback. Không so tổng điểm khi số tiêu chí áp dụng khác nhau.', '',
        '| Phương pháp | Tiêu chí | Trung bình / 2 | Số mẫu chấm | N/A |','| --- | --- | ---: | ---: | ---: |']
    for a in aggregate:
        mean=f"{a['mean']:.3f}" if a['mean'] is not None else 'N/A'
        lines.append(f"| {a['method']} | {KEYS[a['criterion']]} | {mean} | {a['n']} | {a['not_applicable']} |")
    lines += ['', 'Các số đo kiểm chứng claim/JSON/config nằm trong [audit](verification.json), không cộng vào điểm lập luận. Các mẫu thiếu vì phiên dừng sớm được liệt kê ở `missing_fixed_samples` trong audit; không thay bằng mẫu đẹp hơn.', '',
              '[Toàn bộ context và quyết định trước/sau](reasoning_samples.json) · [Điểm và nhận xét máy đọc được](rubric_reviews.json)', '']
    for sample in samples:
        r=ratings[sample['sample_id']];d=sample['decision'];log=os.path.relpath(ROOT/sample['reasoning_log'],b.BASE)
        lines += [f"## {sample['sample_id']}",'',f"Experiment `{sample['experiment_id']}`; decision `{sample['decision_id']}`. [Log gốc]({log}).",'',
                  '**Giả thuyết được ghi trước train:** '+d['hypothesis'],'', '**Lý do:** '+d['rationale'],'',
                  '**Kỳ vọng:** '+d['expected_outcome'],'']
        for key,label in KEYS.items():
            score='N/A' if r['scores'][key] is None else str(r['scores'][key])+'/2'
            lines.append(f"- **{label}: {score}.** {r['reasons'][key]}")
        lines.append('')
    (b.BASE/'REASONING_REVIEW.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':main()
