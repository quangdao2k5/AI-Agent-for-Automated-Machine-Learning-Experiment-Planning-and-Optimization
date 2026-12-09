"""User-facing binary classification sessions with a shared v4 API budget."""
import csv
import io
import json

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from scripts import feedback_allocation_study as base
from scripts.feedback_full_session import fit
from scripts.feedback_threshold import THRESHOLDS
from scripts.grounded_groups import data_profile
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.client import RequestBudgetClient
from scripts.studio_feedback import decision_request, ranking, summarize_batch, validate_plan
from src.data_manager import create_splits, validate_cv_folds
from src.llm.integrity import decode_config
from src.proposer import ProposerBudgetExhausted
from src.registry import get_registry
from src.storage import write_json_atomic

ROOT = base.ROOT
POLICY = json.loads((ROOT/'configs/grounded_cost_policy_v4.json').read_text())
BOUNDARIES = json.loads((ROOT/POLICY['partition_path']).read_text())['boundaries']
METRICS = ('macro_f1', 'recall', 'precision', 'accuracy')
SEED = 42


def parse_csv(raw):
    content = raw.decode('utf-8-sig')
    header = next((r for r in csv.reader(io.StringIO(content)) if r), [])
    if len(header) < 2 or len(set(header)) != len(header) or any(not c.strip() for c in header):
        raise ValueError('CSV cần tiêu đề riêng cho từng cột, dùng dấu phẩy để phân cách.')
    frame = pd.read_csv(io.StringIO(content), dtype=str, keep_default_na=False)
    if frame.empty:
        raise ValueError('Tệp chưa có hàng dữ liệu.')
    return frame


def goal(options):
    primary, secondary = options['metric'], options.get('secondary') or None
    if primary not in METRICS or secondary and (secondary not in METRICS or secondary == primary):
        raise ValueError('Kiểm tra lại chỉ số chính và điều kiện phụ.')
    mode = options['mode']
    if mode not in ('maximize', 'target'):
        raise ValueError('Chế độ tối ưu không hợp lệ.')
    def fraction(key):
        value = float(options[key])
        if not 0 <= value <= 1:
            raise ValueError('Điểm yêu cầu phải nằm trong [0, 1].')
        return value
    return dict(metric=primary, secondary=secondary, minimum=fraction('minimum') if secondary else None,
                mode=mode, target=fraction('target') if mode == 'target' else None)


def prepare(frame, options):
    g = goal(options)
    label, positive = options['label'], options['positive']
    if label not in frame or frame[label].str.strip().eq('').any() or frame[label].nunique() != 2 or positive not in set(frame[label]):
        raise ValueError('Cột nhãn cần đúng hai lớp có tên và bạn cần chọn lớp dương.')
    excluded = options.get('exclude', [])
    if not isinstance(excluded, list) or not set(excluded) <= set(frame) or label in excluded:
        raise ValueError('Danh sách bỏ cột không hợp lệ.')
    raw = frame.drop(columns=[label, *excluded])
    if raw.shape[1] == 0:
        raise ValueError('Cần ít nhất một đặc trưng để huấn luyện.')
    try:
        X = raw.replace(['', '?', 'NA', 'NaN', 'null'], np.nan).apply(pd.to_numeric, errors='raise').astype(float)
    except ValueError as exc:
        raise ValueError('Đặc trưng phải là số. Hãy bỏ các cột văn bản hoặc ID.') from exc
    if np.isinf(X.to_numpy()).any() or X.isna().all().any():
        raise ValueError('Có cột chỉ chứa giá trị thiếu hoặc chứa số vô cực.')
    y = frame[label].eq(positive).astype(int)
    groups = X.groupby(list(X.columns), dropna=False, sort=False).ngroup().to_numpy()
    try:
        split = create_splits(X, y, groups, SEED)
        dev = split['dev_indices']
        folds = [split['cv_folds']]
        for seed in (731, 991):
            repeat = list(StratifiedGroupKFold(3, shuffle=True, random_state=seed).split(X.iloc[dev], y.iloc[dev], groups[dev]))
            validate_cv_folds(repeat, len(dev), y.iloc[dev].to_numpy(), groups[dev])
            folds.append(repeat)
    except ValueError as exc:
        raise ValueError('Không đủ nhóm độc lập ở cả hai lớp để tách test và chạy CV ba fold.') from exc
    return X, y, split, folds, g


def metrics(y, predictions, cutoff):
    actual = np.asarray(y, dtype=int)
    tn, fp, fn, tp = map(int, np.bincount(2*actual + (predictions >= cutoff), minlength=4))
    def ratio(a, b):
        return a/b if b else 0.
    return dict(macro_f1=ratio(tp, 2*tp+fp+fn)+ratio(tn, 2*tn+fp+fn), recall=ratio(tp, tp+fn),
                precision=ratio(tp, tp+fp), accuracy=(tp+tn)/len(actual), TP=tp, FP=fp, FN=fn, TN=tn)


def group_key(profile, g, baseline):
    kind = 'maximize'
    if g['mode'] == 'target':
        gap = max(0., g['target']-baseline)/(1-baseline) if baseline < 1 else 0.
        kind = 'target_lower_gap' if gap <= BOUNDARIES[profile] else 'target_higher_gap'
    return f'{kind}__{profile}'


def curve(action, X, y, folds):
    config = decode_config(action['config'], get_registry())
    repeats = []
    for repeat in folds:
        p = np.empty(len(y))
        for tr, va in repeat:
            p[va] = fit(config, X, y, tr, va, scores=True)
        if not np.isfinite(p).all():
            raise ValueError('Mô hình trả về điểm dự đoán không hữu hạn.')
        repeats.append(p)
    points = []
    for cutoff in map(float, THRESHOLDS):
        rows = [metrics(y, p, cutoff) for p in repeats]
        points.append(dict(cutoff=cutoff, values={k:sum(r[k] for r in rows)/len(rows) for k in METRICS},
                           repeats=rows))
    return points


def choose_point(points, g):
    return max(points, key=lambda p:(ranking(p['values'], g), -abs(p['cutoff']-.5)))


def next_family_batch(candidates, remaining, anchor, ordered):
    """Try the nominated family first, then interleave up to three other families."""
    order = list(dict.fromkeys(candidates[k]['family'] for k in [anchor, *ordered]))
    by_family = [[a for a in remaining if a['family'] == family] for family in order[:4]]
    batch = []
    for level in range(max(map(len, by_family), default=0)):
        batch.extend(options[level] for options in by_family if level < len(options))
        if len(batch) >= 8:
            break
    return batch[:8]


def threshold_options(points, chosen, objective):
    feasible = ranking(chosen['values'], objective)[0]
    return {str(p['cutoff']): p for p in points if ranking(p['values'], objective)[0] == feasible
            and (feasible and p['values'][objective['metric']] >= chosen['values'][objective['metric']] - .002
                 or p == chosen)}


def advise(folder, state, prompt, schema, feedback):
    """Submit aggregate CV evidence and the previous plan; verify the new decision."""
    cap = state['cap']
    config = dict(model=POLICY['model'], max_output_tokens=700, stage_cap_usd=cap, shared_cap_usd=cap,
                  max_stage_api_attempts=3, prior_ledgers=[], api_timeout_seconds=60)
    ledger = folder/'ledger.jsonl'
    client = RequestBudgetClient(ROOT, config, ledger, folder.name, profile=POLICY['input_profile'], case_cap=cap)
    try:
        raw = json.loads(client.chat(prompt,response_schema=schema).text)
        try:
            return validate_plan(raw, schema, feedback)
        except ValueError as exc:
            write_json_atomic(folder/'rejected_decision.json', dict(plan=raw, error=str(exc), feedback=feedback))
            raise
    finally:
        rows = read_rows(ledger)
        state.update(usage=float(spend(rows, False)), charged=float(spend(rows)), calls=len(rows))


def optimize(prepared, folder, state):
    X, y, split, folds, g = prepared
    dev, test = split['dev_indices'], split['test_indices']
    train, labels = X.iloc[dev].reset_index(drop=True), y.iloc[dev].reset_index(drop=True)
    meta = base.make_dataset_summary('upload', train, labels, list(train.columns), [])
    profile = data_profile(dict(n_features=train.shape[1], minority_fraction=float(labels.value_counts(normalize=True).min()),
                                missing_fraction=float(train.isna().to_numpy().mean()), has_categorical=False))
    min_train = min(len(tr) for repeat in folds for tr, _ in repeat)
    catalogue = [action for action in base.catalogue('upload', SEED, meta)
                 if action['config']['hyperparameters'].get('n_neighbors', 1) <= min_train]
    candidates = {a['id']:a for a in catalogue}
    measured, curves = {}, {}
    def save():
        write_json_atomic(folder/'state.json', state)
    def hit(point):
        return g['mode']=='target' and ranking(point['values'],g)[0] and point['values'][g['metric']] >= g['target']
    previous_search = None
    def decision(stage, purpose, choices, facts, feedback):
        prompt, schema = decision_request(g, stage, choices, facts, feedback,
            previous_search['plan'] if previous_search else None, purpose)
        state.update(activity=purpose)
        save()
        try:
            plan = advise(folder,state,prompt,schema,feedback)
        except ProposerBudgetExhausted:
            state['stop_code'] = 'budget_exhausted'
            state['stop'] = 'Dừng trước lần gọi vượt trần API.'
            return None
        except Exception as exc:
            state['stop_code'] = 'proposal_error'
            state['stop'] = f'Dừng gọi GPT ({type(exc).__name__}). Giữ kết quả CV đã đo.'
            return None
        state['decisions'].append(dict(after=len(measured), stage=stage, purpose=purpose, plan=plan, feedback=feedback,
                                       choices=list(choices), measurements=facts, evidence=facts[plan['evidence']]))
        save()
        return plan
    batch = catalogue[:8]
    while batch:
        for action in batch:
            aid = action['id']
            state['activity'] = f'Đo cấu hình {len(measured)+1} · {aid}'
            save()
            try:
                points = curve(action,train,labels,folds)
            except ValueError as exc:
                if not measured:
                    raise
                state['stop_code'] = 'evaluation_error'
                state['stop'] = f'Dừng khi đánh giá {aid}: {exc}. Giữ cấu hình tốt nhất đã đo.'
                break
            default = next(p for p in points if p['cutoff']==.5)
            point = choose_point(points,g)
            if not measured:
                group = group_key(profile,g,default['values'][g['metric']])
                state.update(group=group,cap=POLICY['groups'][group]['cap_usd'],baseline=default['values'])
                if hit(default):
                    point = default
            measured[aid], curves[aid] = point, points
            state['trials'].append(dict(id=aid,config=action['config'],**point))
            save()
            if hit(point):
                state['stop_code'] = 'target_met'
                state['stop'] = 'Đạt mục tiêu và các điều kiện trên CV.'
                break
        feedback = summarize_batch(state['trials'], g, previous_search)
        if previous_search:
            previous_search['outcome'] = feedback['previous_check']
            save()
        if state.get('stop') or len(measured)>=24:
            break
        remaining = [a for a in catalogue if a['id'] not in measured]
        families = {a['family'] for a in remaining}
        eligible = [k for k in measured if candidates[k]['family'] in families]
        if not eligible:
            break
        facts = {k:{'cutoff':p['cutoff'],**p['values']} for k,p in measured.items()}
        plan = decision('search','Chọn cấu hình làm mốc để thử biến thể trong nhóm kế tiếp',eligible,facts,feedback)
        if plan is None:
            break
        ordered = sorted(eligible, key=lambda k:ranking(measured[k]['values'],g), reverse=True)
        batch = next_family_batch(candidates, remaining, plan['choice'], ordered)
        previous_search = state['decisions'][-1]
        previous_search['planned_ids'] = [action['id'] for action in batch]
        save()
    best = max(measured,key=lambda k:ranking(measured[k]['values'],g))
    chosen = measured[best]
    if not state.get('stop'):
        options = threshold_options(curves[best], chosen, g)
        plan = decision('threshold','Chọn ngưỡng phân loại cho cấu hình đã chọn',list(options),
                        {k:v['values'] for k,v in options.items()},feedback)
        if plan:
            chosen = options[plan['choice']]
        if 'stop_code' not in state:
            state['stop_code'] = 'search_complete' if g['mode']=='maximize' else 'target_unmet'
            state['stop'] = 'Hoàn tất lượt tìm kiếm.' if g['mode']=='maximize' else 'Hết lượt tìm kiếm, chưa đạt mục tiêu CV.'
    state.update(winner=best,selected=chosen,feasible=bool(ranking(chosen['values'],g)[0]),activity='Khóa lựa chọn và đánh giá test')
    save()
    prediction = fit(decode_config(candidates[best]['config'], get_registry()), X,y,dev,test,scores=True)
    status = {'proposal_error': 'error', 'evaluation_error': 'error',
              'budget_exhausted': 'budget_exhausted'}.get(state['stop_code'], 'done')
    state.update(test=metrics(y.iloc[test],prediction,chosen['cutoff']), test_rows=len(test), status=status,
                 activity='Đã hoàn tất' if status=='done' else state['stop'])
    save()
