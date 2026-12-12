"""Read and verify saved week 4-6 evidence. No API calls, training or file writes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.audit import audit_session

W4 = ROOT/'artifacts/week4/pilot_20261011_live/sessions/breast_cancer/llm_agent/seed_42/week4_20261011_live'
W5 = ROOT/'artifacts/week5/pilot_20261016/sessions/breast_cancer/llm_agent/seed_42/week5_20261016'
W6 = ROOT/'artifacts/week6/pilot_v1'


def read(path):
    return json.loads(path.read_text())


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def require(ok, message):
    if not ok: raise ValueError(message)


def week4():
    results = lines(W4/'results.jsonl')
    calls = lines(W4/'api_calls.jsonl')
    require(len(results) == 10 and all(r['status'] == 'success' for r in results), 'Week 4 results differ')
    print('TUAN 4: 10/10 experiment ML thanh cong; API responses:', sum(c['status']=='response' for c in calls))
    print(' #  Model                       CV macro-F1')
    for i, r in enumerate(results, 1):
        print(f"{i:2}  {r['config']['model_id']:26} {r['mean_cv_macro_f1']:.6f}")
    print('Best van la LR khoi tao; chua ket luan Agent hon baseline.')
    print('Nguon:', W4.relative_to(ROOT))


def week5():
    audit = audit_session(W5)
    snapshot = read(ROOT/'artifacts/week5/v2_resume_snapshot.json')
    prefix = (W5/'results.jsonl').read_bytes()[:snapshot['first_8_bytes']]
    require(hashlib.sha256(prefix).hexdigest() == snapshot['first_8_results_sha256'], 'Week 5 resume prefix changed')
    print(f"TUAN 5: {audit['successful_experiments']}/20 ML thanh cong; {audit['evidence_claims_checked']} claim so lieu qua audit.")
    print('PASS: prefix 8 luot truoc khi dung giu nguyen SHA-256 sau resume; ket thuc 20 luot.')
    print('Khong suy ra van ban giai thich ML dung chi tu claim so lieu dung.')
    print('Memory:', (W5/'memory.json').relative_to(ROOT))


def decision(slot):
    folder = W6/'sessions/breast_cancer/llm_agent/seed_42'
    results = lines(folder/'results.jsonl')
    require(2 <= slot <= len(results), 'Choose slot 2 through 6')
    entries = lines(folder/'decisions.jsonl')
    entry = next(e for e in entries if e.get('experiment_id') == results[slot-1]['experiment_id'] and e['status']=='executed')
    memory = json.loads(entry['messages'][1]['content'].split('\n', 1)[1])['memory']
    print(f'TUAN 6 - QUYET DINH THUC TE O LUOT {slot}')
    print(json.dumps({'feedback_before_decision': memory['latest_review'],
        'previous_conditional_plans': memory['recent_hypotheses'],
        'LLM_decision': entry['decision'],
        'measured_outcome': entry['outcome'],
        'automatic_validation': entry['evidence_validation']}, ensure_ascii=False, indent=2))
    print('Nguon:', (folder/'decisions.jsonl').relative_to(ROOT))


def week6():
    summary = read(W6/'summary.json')
    print('TUAN 6: pilot Breast Cancer, seed 42, 6 experiment/phuong phap')
    print(f"{'Method':20} {'ML':6} {'Best CV':10} {'Test F1':10} {'Resume':6}")
    total = 0
    for row in summary['runs']:
        folder = W6/row['path']
        results = lines(folder/'results.jsonl')
        final = read(folder/'final_evaluation.json')
        session = read(folder/'session.json')
        require(len(results)==6 and all(r['status']=='success' for r in results), 'ML result mismatch')
        require(final['status']=='success' and final['selection_uses_test'] is False, 'Final evaluation mismatch')
        require(hashlib.sha256((folder/'results.jsonl').read_bytes()).hexdigest()==final['results_sha256'], 'Result hash mismatch')
        require(hashlib.sha256((folder/'model.joblib').read_bytes()).hexdigest()==final['model_sha256'], 'Model hash mismatch')
        best = max(enumerate(results), key=lambda x: (x[1]['mean_cv_macro_f1'], -x[0]))[1]
        require(best['experiment_id']==final['selected_experiment_id'], 'Selection differs from CV incumbent')
        require(final['test_macro_f1']==row['test_macro_f1'], 'Summary differs from final result')
        total += len(results)
        print(f"{row['method']:20} {'6/6':6} {best['mean_cv_macro_f1']:<10.6f} {final['test_macro_f1']:<10.6f} {session.get('resume_count',0)}")
        if row['method'].startswith('llm'):
            audit = audit_session(folder)
            print(f"  audit PASS: responses={audit['api_response_count']}, duplicates={audit['duplicate_proposals']}, checked_claims={audit['evidence_claims_checked']}")
    for snapshot in read(ROOT/'artifacts/week6/paused_snapshot.json'):
        raw = (W6/snapshot['path']/'results.jsonl').read_bytes()[:snapshot['prefix_bytes']]
        require(hashlib.sha256(raw).hexdigest()==snapshot['sha256'], 'Week 6 resume prefix changed')
    print(f'PASS: {total}/30 ML; 5/5 final model/result checks; 5/5 prefix luc dung o luot 3 khong doi.')
    print('Ca nam chon LR khoi tao. Test 1.0 chi thuoc pilot nay, khong phai ket luan tong quat.')
    print('196 test: log lich su artifacts/week6/tests.log; khong phai vua chay lai bo test.')


def release():
    folder = ROOT/'artifacts/week6/freeze_v1'
    manifest = read(folder/'manifest.json')
    archive = folder/'source.tar.gz'
    require(hashlib.sha256(archive.read_bytes()).hexdigest()==manifest['archive_sha256'], 'Archive hash mismatch')
    with tarfile.open(archive) as tar:
        for name, checksum in manifest['files'].items():
            require(hashlib.sha256(tar.extractfile(name).read()).hexdigest()==checksum, f'Archived file changed: {name}')
    changed = [name for name, checksum in manifest['files'].items()
               if not (ROOT/name).exists() or hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=checksum]
    print(f"PASS: archive tuan 6 dung manifest, {len(manifest['files'])} file.")
    print('Source SHA-256:', manifest['source_sha256'])
    print(f'Workspace hien tai co {len(changed)} file cu da doi sau tuan 6 (cong viec toi uu chi phi tuan 7).')
    print('Khong dung verify-release tuan 6 de khang dinh workspace hien tai con giong ban cu.')



def presentation():
    from copy import deepcopy
    from src.llm.memory import validate_evidence
    from src.validator import validate_config
    from src.schemas import ExperimentConfig, PreprocessingConfig
    print('=== 1. DA LAM DUOC VA KET QUA CHAY THAT ===')
    week4()
    week5()
    week6()
    folder = W6/'sessions/breast_cancer/llm_agent/seed_42'
    rows = lines(folder/'results.jsonl')
    entry = next(e for e in lines(folder/'decisions.jsonl')
                 if e.get('experiment_id')==rows[2]['experiment_id'] and e['status']=='executed')
    memory = json.loads(entry['messages'][1]['content'].split('\n', 1)[1])['memory']
    d = entry['decision']
    print('=== 2. DIEM KHAC THE HIEN TRONG MOT QUYET DINH THAT ===')
    print('Optuna trong repo: observe -> study.tell(trial, mean_cv_macro_f1).')
    print('Optuna CUNG chon model/preprocessing; khong phai chi Agent moi lam duoc.')
    print('Agent nhan them chan doan va ke hoach truoc:')
    for diag in memory['diagnostics']:
        metrics = diag['metrics']
        print(json.dumps({'experiment_id': diag['experiment_id'],
            'model': diag['config']['model_id'],
            'CV_F1': metrics.get('mean_cv_macro_f1'),
            'train_F1': metrics.get('mean_train_macro_f1'),
            'gap': metrics.get('train_cv_gap')}, ensure_ascii=False))
    for key in ('hypothesis','rationale','expected_outcome','conditional_plan'):
        print(f'{key}: {d[key]}')
    print('action:', json.dumps(d['config'], ensure_ascii=False))
    print('reflection.plan_update:', d['reflection']['plan_update'])
    print('evidence:', json.dumps(d['evidence'], ensure_ascii=False))
    print('Ket qua Random Forest:', entry['outcome']['mean_cv_macro_f1'])
    print('Doi chieu: chua vuot LR; doi huong khac ke hoach cu can duoc giai thich/cham rubric.')
    print('=== 3. KIEM TRA CO CHU DICH: CO CHE CO THUC SU CHAN KHONG? ===')
    print('Hai vi du sau la du lieu tiem loi de demo validator, KHONG phai response API that.')
    bad = deepcopy(d)
    bad['evidence'][0]['value'] = 0.123456
    try:
        validate_evidence(bad, memory)
    except ValueError as exc:
        print('PASS - metric bia bi chan:', str(exc))
    else:
        raise ValueError('Fabricated evidence unexpectedly accepted')
    invalid = validate_config(ExperimentConfig(model_id='invented_model', hyperparameters={}, preprocessing=PreprocessingConfig(), dataset='breast_cancer'))
    require(not invalid.is_valid, 'Unknown model unexpectedly accepted')
    print('PASS - model ngoai registry bi chan:', invalid.errors)
    blind = read(W6/'sessions/breast_cancer/llm_no_feedback/seed_42/observation.json')
    print('Ablation observation fields:', ', '.join(blind))
    print('Khong co score/diagnostics/latest_review; audit moi request cua ablation da PASS o phan 1.')
    print('LLAMBO da dung LLM voi lich su; MLAgentBench da co agent ML va log.')
    print('Dong gop: he thong quyet dinh co cau truc + claim duoc kiem tra + hanh dong gioi han + doi chung feedback.')
    print('Chua chung minh tinh moi toan cau, suy luan dung hoac hieu nang hon cac cong cu khac.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--section', choices=['all','presentation','week4','week5','week6','decision','release'], default='all')
    parser.add_argument('--slot', type=int, default=3)
    args = parser.parse_args()
    actions = {'week4': week4, 'week5': week5, 'week6': week6,
               'decision': lambda: decision(args.slot), 'release': release, 'presentation': presentation}
    for section in ['week4','week5','week6','decision','release'] if args.section=='all' else [args.section]:
        actions[section]()
        print()


if __name__=='__main__': main()
