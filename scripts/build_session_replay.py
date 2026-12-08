"""Build the offline Maternal seed 42 replay from the locked feedback run."""
import hashlib
import json
import os
from html import escape
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "artifacts/feedback_full_session"
CASE = "maternal_42"
SESSION = BASE / "sessions" / CASE / "feedback"
OUTPUT = ROOT / "artifacts/session_replay/maternal_42.html"
NAMES = {"logistic_regression": "Logistic Regression", "decision_tree": "Decision Tree",
         "random_forest": "Random Forest", "extra_trees": "Extra Trees",
         "hist_gradient_boosting": "Histogram Gradient Boosting", "svc": "SVC",
         "knn": "K-Nearest Neighbors", "gaussian_nb": "Gaussian Naive Bayes"}


def read(path, digest=None):
    raw = path.read_bytes()
    if digest and hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Evidence changed: {path}")
    return json.loads(raw)


def number(x, digits=4):
    return f"{float(x):.{digits}f}".replace(".", ",")


def source(path, label):
    return f'<a href="{escape(os.path.relpath(path, OUTPUT.parent))}">{escape(label)}</a>'


def metric(label, value):
    return f'<div class="metric"><small>{label}</small><strong>{value}</strong></div>'


def build():
    complete = read(SESSION / "complete.json")
    search = read(SESSION / "search_lock.json", complete["search_lock_sha256"])
    contract = read(BASE / "contract.json")
    case = next(c for c in contract["cases"] if c["id"] == CASE)
    results = read(BASE / "results.json")
    read(BASE / "test_lock.json", results["test_lock_sha256"])
    result = next(p["feedback"] for p in results["pairs"] if p["case"] == CASE)
    read(BASE / "test" / CASE / "feedback.json", result["test_sha256"])
    catalog = {a["id"]: a for a in case["catalogue"]}
    ids = [aid for batch in search["rounds"] for aid in batch["executed"]]
    if len(ids) != 24 or set(ids) != set(search["scores"]) or len(set(ids)) != 24:
        raise ValueError("Incomplete search")
    winner = search["winner"]
    if result["model"] != winner or result["threshold"] != complete["threshold"]:
        raise ValueError("Result does not match locked decision")
    scores = {k: mean(v) for k, v in search["scores"].items()}

    def trial_link(aid):
        i = ids.index(aid) + 1
        return f'<a href="#trial-{i}">Lượt {i} · {number(scores[aid])}</a>'

    trials, bars = [], []
    for i, aid in enumerate(ids, 1):
        action = catalog[aid]
        name = NAMES[action["family"]]
        cv = search["scores"][aid]
        config = escape(json.dumps(action["config"], ensure_ascii=False, indent=2))
        origin = "Nhóm tám cấu hình khởi tạo" if i <= 8 else f'Nhóm Python phân bổ theo quyết định sau lượt {8 if i <= 16 else 16}'
        trials.append(f'''<details class="trial" id="trial-{i}"><summary><span>{i:02d}</span>
          <strong>{name}</strong><b>{number(scores[aid])}</b></summary><p>{origin} · <code>{escape(aid)}</code></p>
          <p>Macro-F1 ở hai lần CV: {number(cv[0], 6)} và {number(cv[1], 6)}.</p><pre>{config}</pre></details>''')
        bars.append(f'<a href="#trial-{i}" aria-label="Lượt {i}, {name}, {number(scores[aid])}" title="Lượt {i} · {name} · {number(scores[aid])}"><i style="height:{scores[aid]*100:.4f}%"></i></a>')

    cards = []
    for batch, checkpoint in enumerate((8, 16), 1):
        key = f"search_after_{checkpoint}"
        path = SESSION / f"{key}.json"
        logged = read(path, complete["decision_sha256"][key])
        decision = logged["accepted"]
        anchor = decision["action_id"]
        batch_ids = search["rounds"][batch]["executed"]
        variants = [aid for aid in batch_ids if catalog[aid]["family"] == catalog[anchor]["family"]]
        # Vietnamese paraphrase of the two archived Maternal plans, not an inferred target.
        if anchor != "random_forest_0" or "0.86" not in decision["expectation"]:
            raise ValueError("Editorial summary no longer matches the archived plan")
        basis = " · ".join(trial_link(aid) for aid in decision["basis_ids"])
        leader = max(ids[:checkpoint], key=scores.get)
        measured = " · ".join(trial_link(aid) for aid in variants)
        hit = any(scores[a] > .86 for a in variants) if checkpoint == 8 else any(scores[a] >= .86 for a in variants)
        outcome = "Đạt kỳ vọng" if hit else "Chưa đạt kỳ vọng"
        target = "vượt 0,86" if checkpoint == 8 else "đạt ít nhất 0,86"
        check_leader = (f'<p>Điểm cao nhất đã đo thuộc <code>{escape(leader)}</code> ({number(scores[leader])}). '
                        'Nhận xét “cao nhất” của GPT không khớp log ở mốc này.</p>' if leader != anchor else '')
        cards.append(f'''<article id="after-{checkpoint}"><span class="stage">SAU LƯỢT {checkpoint} · GPT ĐỀ XUẤT</span>
          <h3>Thử tiếp các biến thể Random Forest</h3>
          <div class="decision-grid"><div><b>Bằng chứng GPT viện dẫn</b><p>{basis}.</p>
          <p>Random Forest gốc đạt {number(scores[anchor])}, cao hơn Logistic Regression ở cả hai lần CV.</p>{check_leader}</div>
          <div><b>Kỳ vọng trước khi chạy</b><p>Biến thể Random Forest có thể {target} macro-F1 trung bình trên hai lần CV.</p></div></div>
          <p class="evidence"><b>{outcome}.</b> Python phân bổ 8 cấu hình cho lượt {checkpoint+1}–{checkpoint+8}.
          Hai biến thể của họ được GPT chọn có kết quả {measured}.</p>
          <details><summary>Đọc lý do và kỳ vọng gốc của GPT</summary><p lang="en">{escape(decision["reason"])}</p>
          <p lang="en">{escape(decision["expectation"])}</p>{source(path, "Mở bản ghi quyết định")}</details></article>''')

    path = SESSION / "threshold.json"
    decision = read(path, complete["decision_sha256"]["threshold"])
    obs = {r["threshold"]: r for r in json.loads(decision["messages"][1]["content"])["validation_observations"]}
    cutoff = result["threshold"]
    cv_comparison = []
    for k in ("0.50", cutoff):
        a, b = obs[k]["macro_f1_per_repeat"]
        cv_comparison.append(f'<p>Ngưỡng {number(k,2)} · {number(a)} và {number(b)} macro-F1.</p>')
    final_cv = mean([*search["scores"][winner], search["finalists"][winner][0]])
    cards.append(f'''<article id="threshold"><span class="stage">SAU LƯỢT 24 · CHỌN CẤU HÌNH VÀ NGƯỠNG</span>
      <h3>Khóa Random Forest và ngưỡng {number(cutoff,2)}</h3><div class="decision-grid"><div><b>Python chọn cấu hình</b>
      <p>Đo thêm lần CV thứ ba cho ba cấu hình dẫn đầu. <code>{winner}</code> đứng đầu theo trung bình ba lần ({number(final_cv)}).</p></div>
      <div><b>GPT chọn ngưỡng phân loại</b>{''.join(cv_comparison)}</div></div>
      <details><summary>Xem bằng chứng chọn ngưỡng</summary><p lang="en">{escape(decision["accepted"]["reason"])}</p>
      {source(path,"Mở số đo cho từng ngưỡng")}</details></article>''')

    metrics = ''.join([metric("Macro-F1 test", number(result["test_macro_f1"])),
                       metric("Cấu hình đã chạy", "24 / 24"), metric("Lần gọi GPT", str(complete["requests"])),
                       metric("Ngưỡng phân loại", number(cutoff, 2))])
    css = (ROOT / "web/session_replay/style.css").read_text()
    return f'''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Maternal Health Risk · Nhật ký tối ưu ML</title><style>{css}</style><body><div class="shell">
    <aside><div class="brand"><span class="symbol" aria-hidden="true"><i></i><i></i><i></i></span>ML Agent</div>
    <nav aria-label="Các phần của phiên"><a href="#overview">Tổng quan</a><a href="#decisions">Quyết định của Agent</a>
    <a href="#trials">24 lượt thí nghiệm</a><a href="#result">Kết quả cuối</a></nav><footer>Phiên đã hoàn tất<br>04 tháng 12, 2026</footer></aside>
    <main><div class="crumb">Lịch sử thực nghiệm &nbsp;/&nbsp; Xem lại phiên</div><header id="overview"><h1>Maternal Health Risk</h1>
    <p>Tối đa hóa macro-F1 &nbsp;·&nbsp; Seed 42 &nbsp;·&nbsp; GPT-5 mini có feedback</p></header><div class="metrics">{metrics}</div>
    <section><h2>Diễn biến thực nghiệm</h2><div class="panel"><div class="legend">Macro-F1 trung bình hai lần CV · thang 0–1</div>
    <div class="chart">{''.join(bars)}</div><div class="axis"><span>Lượt 1</span><span>8</span><span>16</span><span>24</span></div>
    <p class="sub">Chọn một cột để mở cấu hình và điểm từng lần CV.</p></div></section>
    <section id="decisions"><h2>Quyết định của Agent</h2>{''.join(cards)}</section>
    <section id="trials"><h2>24 lượt thí nghiệm</h2><div class="panel trials">{''.join(trials)}</div>
    {source(SESSION/"search_lock.json","Mở lịch sử thực thi gốc")}</section>
    <section id="result"><h2>Kết quả cuối</h2><div class="summary-grid"><div class="panel"><h3>Macro-F1 test · {number(result["test_macro_f1"],6)}</h3>
    <p>Đánh giá trên {result["test_samples"]} mẫu giữ riêng sau khi khóa cấu hình và ngưỡng. Cùng model ở ngưỡng 0,50 đạt {number(result["at_default"],6)}.</p>
    {source(BASE/"results.json","Mở kết quả đo")}</div><div class="panel"><h3>Hoàn tất 24 cấu hình</h3>
    <p>Chi phí API theo usage {number(complete["usage_usd"],8)} USD. Chi phí tính vào ngân sách {number(complete["budget_usd"],8)} USD trên trần {number(case["cap_usd"],3)} USD.</p>
    {source(SESSION/"complete.json","Mở tổng kết phiên")}</div></div></section></main></div>
    <script>
    function showTrial() {{
      const el = document.getElementById(location.hash.slice(1));
      if (el && el.matches('details.trial')) {{ el.open = true; el.scrollIntoView(); }}
    }}
    window.addEventListener('hashchange',showTrial); showTrial();
    document.querySelectorAll('a[href^="#trial-"]').forEach(a => a.addEventListener('click', () => {{
      document.getElementById(a.hash.slice(1)).open = true;
    }}));
    </script></body></html>'''


if __name__ == "__main__":
    page = build()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(page, encoding="utf-8")
    print(OUTPUT)
