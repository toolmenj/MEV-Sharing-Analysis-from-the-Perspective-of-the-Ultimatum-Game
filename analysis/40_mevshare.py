"""擴展分析 方向 2：使用者 → Searcher 這一層（MEV-Share 退款）。

來源：Flashbots 公開 S3 的 protect/mevshare/YYYY-MM/YYYY-MM-DD.csv（2022-10 起，每列一筆退款：
使用者交易、Searcher 的跟單交易、退給使用者的金額、經手的 Builder）。
這份資料沒有 Searcher 的利潤，也沒有落選的出價，所以「退款占幾成」算不出來。
改看：每月有幾個 Searcher 在做跟單、最大的幾家占多少（集中度），以及每筆退款金額怎麼隨集中度變。
輸出：data/raw/mevshare/*.csv、results/ext_mevshare.json、report/figures/ext_mevshare_monthly.png
用法：python analysis/40_mevshare.py   （可中斷後續跑）
"""
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "mevshare"
RAW.mkdir(parents=True, exist_ok=True)
RES, FIG = ROOT / "results", ROOT / "report" / "figures"
BUCKET = "https://flashbots-data.s3.us-east-2.amazonaws.com/"
PREFIX = "protect/mevshare/"
S = requests.Session()
plt.rcParams["font.family"] = "Microsoft JhengHei"
plt.rcParams["axes.unicode_minus"] = False
PURPLE, GREY, INK, GREEN = "#5B3FA6", "#8A8A99", "#22223B", "#0A8F6B"


def list_keys():
    keys, token = [], None
    while True:
        params = {"list-type": "2", "prefix": PREFIX, "max-keys": "1000"}
        if token:
            params["continuation-token"] = token
        r = S.get(BUCKET, params=params, timeout=60)
        r.raise_for_status()
        keys += re.findall(r"<Key>([^<]+)</Key>", r.text)
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", r.text)
        if not m:
            break
        token = m.group(1).replace("&amp;", "&")
    return [k for k in keys if re.search(r"/\d{4}-\d{2}/\d{4}-\d{2}-\d{2}\.csv$", k)]


def get(key):
    dest = RAW / key.split("/")[-1]
    if dest.exists():
        return True
    for i in range(5):
        try:
            r = S.get(BUCKET + key, timeout=60)
            if r.status_code == 200:
                dest.write_bytes(r.content)
                return True
        except Exception:
            pass
        time.sleep(1 + 2 * i)
    return False


def q(s, ps=(0.05, 0.25, 0.5, 0.75, 0.95)):
    s = pd.Series(s).dropna()
    return {"n": int(len(s)), "mean": float(s.mean()), **{f"p{int(p * 100)}": float(s.quantile(p)) for p in ps}}


def hhi(s):
    p = s.value_counts(normalize=True)
    return float((p ** 2).sum())


def extra(h):
    h = str(h)
    if not h.startswith("0x"):  # 較舊的檔案直接存文字，不是十六進位
        return h.strip()
    try:
        t = bytes.fromhex(str(h)[2:]).decode("utf-8", "ignore")
    except Exception:
        return ""
    return "".join(ch for ch in t if ch.isprintable()).strip()


def main():
    keys = list_keys()
    print(f"每日檔 {len(keys)} 個：{keys[0]} ～ {keys[-1]}", flush=True)
    with ThreadPoolExecutor(max_workers=12) as ex:
        ok = sum(ex.map(get, keys))
    print(f"下載成功 {ok}/{len(keys)}", flush=True)

    frames = []
    for p in sorted(RAW.glob("*.csv")):
        try:
            f = pd.read_csv(p, usecols=["block_number", "block_time", "extra_data", "user_tx_hash",
                                        "backrun_tx_from", "refund_value_eth", "is_mevshare"])
        except (pd.errors.EmptyDataError, ValueError):
            continue
        frames.append(f)
    d = pd.concat(frames, ignore_index=True)
    d["is_mevshare"] = d["is_mevshare"].astype(str).str.lower() == "true"
    d = d[d.is_mevshare & (d.refund_value_eth > 0)].copy()
    d["month"] = pd.to_datetime(d.block_time).dt.strftime("%Y-%m")
    d["builder"] = d.extra_data.map(extra)
    d["searcher"] = d.backrun_tx_from.str.lower()

    out = {"source": BUCKET + PREFIX, "daily_files": len(keys),
           "date_lo": str(d.block_time.min()), "date_hi": str(d.block_time.max()),
           "refunds": int(len(d)), "user_txs": int(d.user_tx_hash.nunique()),
           "total_refund_eth": float(d.refund_value_eth.sum()),
           "refund_eth_per_refund": q(d.refund_value_eth),
           "searchers": int(d.searcher.nunique()),
           "searcher_hhi_overall": hhi(d.searcher)}
    top = d.searcher.value_counts(normalize=True)
    out["searcher_top1_share"], out["searcher_top3_share"] = float(top.iloc[0]), float(top.iloc[:3].sum())
    bt = d.builder.value_counts(normalize=True)
    out["builder_share_top5"] = {k: float(v) for k, v in bt.iloc[:5].items()}

    m = d.groupby("month").agg(refunds=("refund_value_eth", "size"),
                               refund_eth=("refund_value_eth", "sum"),
                               median_refund_eth=("refund_value_eth", "median"),
                               searchers=("searcher", "nunique"),
                               searcher_hhi=("searcher", hhi)).reset_index()
    m = m[m.refunds >= 100]  # 筆數太少的月份不算
    out["monthly"] = m.to_dict("records")
    rho = m[["searcher_hhi", "median_refund_eth"]].corr(method="spearman").iloc[0, 1]
    out["spearman_monthly_searcher_hhi_vs_median_refund"] = float(rho)
    out["months_used"] = int(len(m))
    (RES / "ext_mevshare.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in out.items() if k != "monthly"}, ensure_ascii=False, indent=2))

    fig, ax1 = plt.subplots(figsize=(10, 4.8))
    x = np.arange(len(m))
    ax1.bar(x, m.searcher_hhi, color=PURPLE, alpha=0.8, label="Searcher 集中度（左軸）")
    ax1.set_ylabel("Searcher 集中度（0 到 1，越大越集中）", fontsize=11, color=INK)
    ax2 = ax1.twinx()
    ax2.plot(x, 1e6 * m.median_refund_eth, color=GREEN, lw=2, marker="o", ms=3, label="每筆退款中位數（右軸）")
    ax2.set_ylabel("每筆退款中位數（百萬分之一 ETH）", fontsize=11, color=INK)
    step = max(1, len(m) // 12)
    ax1.set_xticks(x[::step])
    ax1.set_xticklabels(m.month.iloc[::step], rotation=45, fontsize=9)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, frameon=False, fontsize=11, loc="upper right")
    for a in (ax1, ax2):
        a.spines["top"].set_visible(False)
    ax1.set_title("MEV-Share：每月 Searcher 集中度與使用者拿到的退款", fontsize=15, color=INK, loc="left", pad=10)
    fig.text(0.01, 0.01, f"資料：Flashbots 公開的 MEV-Share 退款紀錄，{m.month.iloc[0]} 至 {m.month.iloc[-1]}，只算退款 100 筆以上的月份。",
             fontsize=10, color=GREY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(FIG / "ext_mevshare_monthly.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
