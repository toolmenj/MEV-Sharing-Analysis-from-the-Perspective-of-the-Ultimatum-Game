"""從 data/processed/slots.csv 算「只用出價清單完整的單一 relay」的比值分布，輸出 slides/hist_complete.json。

用法：python slides/make_hist_complete.py
欄位 ratio_single_complete_relay 由 analysis/04_analyze.py 產生（對手最高出價 ÷ 得標價，同一個 relay 內比較）。
"""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = csv.DictReader(open(os.path.join(ROOT, "data", "processed", "slots.csv"), encoding="utf-8"))
r = sorted(float(x["ratio_single_complete_relay"]) for x in rows if x["ratio_single_complete_relay"] not in ("", "nan"))
n = len(r)


def share(f):
    return sum(1 for v in r if f(v)) / n


edges = [0.90 + 0.02 * i for i in range(11)]  # 0.90 … 1.10
labels = ["<0.90"] + [f"{e:.2f}" for e in edges[:-1]] + [">1.10"]
counts = [0] * len(labels)
for v in r:
    if v < 0.90:
        counts[0] += 1
    elif v >= 1.10:
        counts[-1] += 1
    else:
        counts[1 + min(int((v - 0.90) / 0.02 + 1e-9), 9)] += 1
assert sum(counts) == n

out = {
    "labels": labels,
    "counts": counts,
    "n": n,
    "median": r[n // 2] if n % 2 else (r[n // 2 - 1] + r[n // 2]) / 2,
    "within_1pct": share(lambda v: abs(v - 1) <= 0.01),
    "within_5pct": share(lambda v: abs(v - 1) <= 0.05),
    "within_10pct": share(lambda v: abs(v - 1) <= 0.10),
    "below_90pct": share(lambda v: v < 0.9),
    "below_50pct": share(lambda v: v < 0.5),
    "above_1": share(lambda v: v > 1),
    "above_1_by_1pct": share(lambda v: v > 1.01),
}
json.dump(out, open(os.path.join(ROOT, "slides", "hist_complete.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
