"""
io_sector_compare.py の結果（output/*.csv）からグラフを作る
  fig1_selected.png ：8部門に100億円ずつ（生産誘発・雇用者所得・CO2）
  fig2_scatter.png  ：全104部門の雇用者所得とCO2
  fig3_13.6t.png    ：13.6兆円の使い道の比較（例4・例5・介護）
実行：  python io_sector_charts.py [出力フォルダ]
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

OUT = sys.argv[1] if len(sys.argv) > 1 else "output"
CANDIDATES = ["Hiragino Sans", "Noto Sans CJK JP", "IPAexGothic", "IPAGothic", "IPAPGothic", "Yu Gothic", "Meiryo"]
installed = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = next((f for f in CANDIDATES if f in installed), "sans-serif")
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#999999", "axes.labelcolor": "#191919",
                     "xtick.color": "#666666", "ytick.color": "#666666",
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6,
                     "axes.axisbelow": True, "savefig.dpi": 200})
TEXT, TEXT2 = "#191919", "#666666"
GROUP = {"ケア": "#257de0", "建設": "#f47230", "製造": "#00b894"}
STACK = ["#1f63b8", "#5aa0ec", "#a9cdf6"]   # 直接・第1次・第2次（青の濃→淡）

sel = pd.read_csv(os.path.join(OUT, "result_selected.csv"), dtype={"コード": str})
alldf = pd.read_csv(os.path.join(OUT, "result_all_sectors.csv"), dtype={"コード": str})

# ---------------------------------------------------------------
# 図1：8部門の比較
# ---------------------------------------------------------------
fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), sharey=True)
y = np.arange(len(sel))[::-1]
labels = sel["部門"].tolist()

ax = axes[0]
left = np.zeros(len(sel))
for k, c in zip(["直接効果", "第1次間接", "第2次間接"], STACK):
    ax.barh(y, sel[k], left=left, color=c, height=0.62, edgecolor="white", linewidth=1.5, label=k)
    left += sel[k]
for yi, t in zip(y, left):
    ax.text(t + 3, yi, f"{t:.0f}", va="center", fontsize=9, color=TEXT)
ax.set_title("生産誘発額（億円）", fontsize=11, color=TEXT, loc="left")
ax.legend(frameon=False, fontsize=8, loc="lower right")
ax.set_yticks(y, labels)
ax.set_xlim(0, 310)

ax = axes[1]
cols = [GROUP[g] for g in sel["グループ"]]
ax.barh(y, sel["雇用者所得"], color=cols, height=0.62)
for yi, t in zip(y, sel["雇用者所得"]):
    ax.text(t + 1.5, yi, f"{t:.0f}", va="center", fontsize=9, color=TEXT)
ax.set_title("雇用者所得（億円）", fontsize=11, color=TEXT, loc="left")
ax.set_xlim(0, 115)

ax = axes[2]
a = sel["CO2_第1次まで(t)"] / 1e4
b = sel["CO2_第2次(t)"] / 1e4
ax.barh(y, a, color=cols, height=0.62, edgecolor="white", linewidth=1.5, label="第1次まで")
ax.barh(y, b, left=a, color=cols, alpha=0.4, height=0.62, edgecolor="white", linewidth=1.5, label="第2次（所得→消費）")
for yi, t in zip(y, a + b):
    ax.text(t + 0.05, yi, f"{t:.1f}", va="center", fontsize=9, color=TEXT)
ax.set_title("CO2誘発排出量（万t）", fontsize=11, color=TEXT, loc="left")
ax.set_xlim(0, 3.8)
ax.legend(frameon=False, fontsize=8, loc="lower right")

handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in GROUP.values()]
fig.legend(handles, [f"{g}" for g in GROUP], ncol=3, frameon=False, loc="upper right",
           bbox_to_anchor=(0.99, 1.0), fontsize=9)
fig.suptitle("同じ100億円の需要を与えたときの効果（第2次波及まで）", x=0.01, ha="left", fontsize=13, color=TEXT)
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig(os.path.join(OUT, "fig1_selected.png"))
plt.close(fig)

# ---------------------------------------------------------------
# 図2：全部門の散布図
# ---------------------------------------------------------------
care = ["644", "641", "631", "643"]
build = ["413", "411"]
make = ["351", "321"]
OFFSET = {"644": (-10, -22), "643": (-30, 14), "631": (-10, 10), "641": (-10, 10),
          "413": (-20, 16), "411": (6, -12), "351": (6, 4), "321": (6, 4)}
fig, ax = plt.subplots(figsize=(9, 6))
other = alldf[~alldf["コード"].isin(care + build + make)]
ax.scatter(other["雇用者所得"], other["CO2(t)"] / 1e4, s=40, color="#c4c4c4", edgecolor="white", linewidth=1, label="その他の部門")
for grp, cs in [("ケア", care), ("建設", build), ("製造", make)]:
    d = alldf[alldf["コード"].isin(cs)]
    ax.scatter(d["雇用者所得"], d["CO2(t)"] / 1e4, s=80, color=GROUP[grp], edgecolor="white", linewidth=1.5, label=grp, zorder=3)
    for _, r in d.iterrows():
        dx, dy = OFFSET.get(r["コード"], (6, 4))
        ax.annotate(r["部門"], (r["雇用者所得"], r["CO2(t)"] / 1e4), xytext=(dx, dy),
                    textcoords="offset points", fontsize=9, color=TEXT,
                    arrowprops=dict(arrowstyle="-", color="#999999", lw=0.6) if abs(dy) > 8 else None)
# 目立つ部門にも名前
for c, (dx, dy) in {"261": (6, 2), "262": (6, -4), "481": (6, -12), "461": (6, -4), "211": (6, -6),
                    "593": (-10, -16), "669": (6, -12), "531": (-40, -16), "572": (-10, 8)}.items():
    r = alldf[alldf["コード"] == c]
    if len(r):
        r = r.iloc[0]
        ax.annotate(r["部門"].replace("（自家輸送を除く。）", ""), (r["雇用者所得"], r["CO2(t)"] / 1e4), xytext=(dx, dy),
                    textcoords="offset points", fontsize=8, color=TEXT2)
ax.set_yscale("log")
ax.set_xlabel("雇用者所得（億円）　→ 多いほど家計の所得が増える")
ax.set_ylabel("CO2誘発排出量（万t、対数目盛）　↓ 少ないほど良い")
ax.set_title("全104部門に100億円ずつ需要を与えた場合：所得とCO2", loc="left", fontsize=12, color=TEXT)
ax.legend(frameon=False, fontsize=9, loc="lower left")
ax.text(0.99, 0.02, "右下ほど「所得が多くCO2が少ない」", transform=ax.transAxes, ha="right", fontsize=9, color=TEXT2)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig2_scatter.png"))
plt.close(fig)

# ---------------------------------------------------------------
# 図3：13.6兆円の使い道の比較（例4・例5は資料の実行結果）
# ---------------------------------------------------------------
c13 = pd.read_csv(os.path.join(OUT, "result_care_13.6t.csv")).iloc[0]
cases = {
    "例4：化石燃料の値下げ": {"生産誘発": 17.48, "粗付加価値": 9.28, "雇用者所得": 4.43, "CO2": 6724},
    "例5：太陽光の国内生産・設置": {"生産誘発": 29.29, "粗付加価値": 14.50, "雇用者所得": 7.90, "CO2": 3156},
    "分析4：介護サービス": {"生産誘発": c13["生産誘発"], "粗付加価値": c13["粗付加価値"],
                        "雇用者所得": c13["雇用者所得"], "CO2": c13["CO2"] / 1e4},
}
CASECOL = ["#257de0", "#f47230", "#00b894"]
fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [3, 1.3]})
ax = axes[0]
keys = ["生産誘発", "粗付加価値", "雇用者所得"]
x = np.arange(len(keys))
wdt = 0.26
for i, (name, d) in enumerate(cases.items()):
    vals = [d[k] for k in keys]
    ax.bar(x + (i - 1) * wdt, vals, wdt - 0.02, color=CASECOL[i], label=name)
    for xi, vv in zip(x + (i - 1) * wdt, vals):
        ax.text(xi, vv + 0.4, f"{vv:.2f}", ha="center", fontsize=8, color=TEXT)
ax.set_xticks(x, keys)
ax.set_ylabel("兆円")
ax.set_title("経済波及効果（兆円）", loc="left", fontsize=11, color=TEXT)
ax.legend(frameon=False, fontsize=9)
ax = axes[1]
vals = [d["CO2"] for d in cases.values()]
ax.bar(range(3), vals, 0.6, color=CASECOL)
for i, vv in enumerate(vals):
    ax.text(i, vv + 80, f"{vv:,.0f}", ha="center", fontsize=8, color=TEXT)
ax.set_xticks(range(3), ["例4", "例5", "介護"])
ax.set_title("CO2誘発排出量（万t）", loc="left", fontsize=11, color=TEXT)
ax.text(0.0, -0.2, "※例5は建設時のみ。運転で年4,137万t削減（資料）", transform=ax.transAxes, fontsize=7.5, color=TEXT2)
fig.suptitle("13.6兆円の使い道による比較", x=0.01, ha="left", fontsize=13, color=TEXT)
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig(os.path.join(OUT, "fig3_13.6t.png"))
plt.close(fig)
print("saved figures to", OUT)
