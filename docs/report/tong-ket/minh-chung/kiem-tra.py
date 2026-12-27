"""Tính lại các chỉ số trong báo cáo Project III từ các số đo đã lưu. Chỉ cần Python 3."""
import csv
from collections import defaultdict
from math import isclose
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parent


def rows(name):
    with (ROOT / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def verify(condition, detail):
    if not condition:
        raise ValueError("Sai lệch ở " + detail)


def equal(value, saved, detail):
    verify(isclose(value, float(saved), abs_tol=1e-12, rel_tol=1e-12), detail)


def group_mean(data, dimensions, value):
    if not dimensions:
        return mean(value(item) for item in data)
    groups = defaultdict(list)
    for item in data:
        groups[item[dimensions[0]]].append(item)
    return mean(group_mean(part, dimensions[1:], value) for part in groups.values())


def macro_f1(row):
    tp, tn, fp, fn = (int(row[key]) for key in ("TP", "TN", "FP", "FN"))
    score = tp / (2 * tp + fp + fn) + tn / (2 * tn + fp + fn)
    equal(score, row["macro_f1"], row["dataset"])
    return score


def evaluate():
    scores = defaultdict(dict)
    tests = rows("ket-qua")
    for item in tests:
        scores[item["method"]][item["dataset"]] = macro_f1(item)
    verify(len(tests) == 15 and len(scores) == 5, "số phiên đối chứng")
    print("Macro-F1 trung bình trên tập kiểm tra")
    for method, data in scores.items():
        verify(len(data) == 3, method)
        print(f"  {method:<23} {mean(data.values()):.5f}")
    main = scores["ML Studio từng lượt"]
    for row in rows("bootstrap"):
        k = row["dataset"]
        equal(main[k] - scores[row["reference"]][k], row["difference"], k)
    diff = mean(main.values()) - mean(scores["Theo luật"].values())
    print(f"Chênh lệch so với luật {diff:+.5f}")
    print(f"Thử nghiệm đổi hướng {mean(map(macro_f1, rows('doi-huong'))):.5f}")
    runs = [r for r in tests if r["method"] == "ML Studio từng lượt"]
    print(f"Tổng chi phí API của ba phiên {sum(float(r['api_usd']) for r in runs):.8f} USD")
    changes = rows("de-xuat")
    for row in changes:
        equal(float(row["new_macro_f1_at_fixed_cutoff"]) - float(row["reference_macro_f1"]),
              row["delta"], row["trial"])
    deltas = [float(r["delta"]) for r in changes]
    verify(len(deltas) == 48, "số lượt đề xuất")
    print("Macro-F1 tại ngưỡng gốc, số lượt tăng, hòa, giảm",
          sum(d > 0 for d in deltas), deltas.count(0), sum(d < 0 for d in deltas))
    journal = rows("nhat-ky")
    verify(len(journal) == 24, "nhật ký")
    winner = max(journal, key=lambda t: float(t["macro_f1"]))
    print("Lượt được chọn trên Taiwanese Bankruptcy", winner["trial"])
    grouped = defaultdict(lambda: defaultdict(list))
    data = rows("phan-nhom")
    verify(len(data) == 18, "số tỷ lệ phân nhóm")
    for row in data:
        b = float(row["LR"])
        rate = (float(row["target"]) - b) / (1 - b)
        equal(rate, row["p"], row["dataset"])
        grouped[row["group"]][row["dataset"]].append(rate)
    for group, datasets in grouped.items():
        print(f"Mốc nhóm {group} {median(map(median, datasets.values())):.2%}")
    target, maximum = rows("muc-tieu"), rows("toi-da-hoa")
    caps = {r["key"]: float(r["usd"]) for r in rows("tran-chi-phi")}
    verify(len(target) == 39 and len(maximum) == 72 and len(caps) == 6, "số yêu cầu")
    for row in target:
        equal(mean(float(row[f"fold_{i}"]) for i in range(1, 10)), row["target_cv"], row["id"])
        equal(caps[row["group"]], row["cap_usd"], row["id"])
    for row in rows("diem-gpt"):
        model = row["model"]
        gains = [r for r in maximum if r["model"] == model]
        verify(len(gains) == 24, model)
        for r in gains:
            b = float(r["baseline"])
            equal((float(r["best_cv"]) - b) / (1 - b), r["gain"], model)
        def hit(item):
            return int(float(item[model + "_best_cv"]) >= float(item["target_cv"]))
        equal(sum(map(hit, target)), row["hits"], model)
        t = 50 * group_mean(target, ["group", "dataset", "seed"], hit)
        g = 30 * group_mean(gains, ["profile"], lambda r: float(r["gain"]))
        v = 20 * int(row["executed"]) / int(row["calls"])
        for key, score in zip(("T_50", "G_30", "V_20", "total"), (t, g, v, t + g + v)):
            equal(score, row[key], model + " " + key)
        print(f"{model} đạt {row['hits']}/39, tổng điểm {t+g+v:.2f}/100")
    for file, key in [("01-Sonar.csv", "macro_f1"), ("02-Churn.csv", "recall")]:
        entries = [r for r in rows("tai-len") if r["file"] == file]
        verify(len(entries) == 24, file)
        best = max((r for r in entries if key == "macro_f1" or float(r["precision"]) >= .85),
                   key=lambda r: (float(r[key]), float(r["precision"]) if key == "recall" else 0))
        verify(best["winner"] == "True", file)
        print(f"{file} chọn lượt {best['turn']}, {key} {float(best[key]):.5f}")


if __name__ == "__main__":
    evaluate()
