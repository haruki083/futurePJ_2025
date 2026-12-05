"""
産業連関分析の応用：同じ100億円を「どの産業」に使うと、所得とCO2はどう違うか

仮説：
  H1 介護・医療・教育などのケア系サービスに100億円の需要を与えると、
     公共事業や製造業に与えた場合より、雇用者所得（家計の手取りの元）が多い
  H2 しかもCO2の誘発排出量は少ない（「所得」と「脱炭素」の両立）
  H3 ただし生産誘発額（波及倍率）では公共事業・製造業に劣る
     （＝波及倍率だけで政策を評価すると、ケア産業を過小評価する）

方法：授業の例2〜例5と同じモデル（輸入を考慮した競争輸入型・第2次波及まで）
  1. 選んだ8部門に100億円ずつ需要を与えて比べる
  2. 全108部門で同じ計算をして、ケア系の順位を確かめる（選び方の偏りの点検）
  3. 平均消費性向を0.5〜0.8に変えても結論が変わらないか確かめる
  4. 例4・例5と同じ13.6兆円を「介護」に使った場合と比べる

データ：
  総務省「令和2年（2020年）産業連関表」統合中分類（単位：100万円）000954302.xlsx
  国立環境研究所「3EID」2020年表・簡易版（ワークシート「E」）2020IOT_excl_int.xlsx
実行：  python io_sector_compare.py 000954302.xlsx 2020IOT_excl_int.xlsx [出力フォルダ]

出典表示：南齋規介 (2025) 産業連関表による環境負荷原単位データベース(3EID), 国立環境研究所
"""

import os
import sys

import numpy as np
import pandas as pd

# ---------------------------------------------------------------
# 0. シナリオと仮定
# ---------------------------------------------------------------
DEMAND = 10_000          # 100億円（100万円単位）
PROPENSITY = 0.65        # 平均消費性向（2025年 勤労者世帯 65.0%）
SELECTED = {             # 比べる部門（コード: 表示名, グループ）
    "644": ("介護", "ケア"),
    "641": ("医療", "ケア"),
    "631": ("教育", "ケア"),
    "643": ("社会保険・社会福祉", "ケア"),
    "413": ("公共事業", "建設"),
    "411": ("建築", "建設"),
    "351": ("乗用車", "製造"),
    "321": ("電子デバイス", "製造"),
}
CARE = ["644", "641", "631", "643"]
EXCLUDE = ["553", "691", "681", "573", "711"]   # 帰属家賃・分類不明・事務用品・自家輸送（最終需要がない仮設部門）
OUT = sys.argv[3] if len(sys.argv) > 3 else "."

# ---------------------------------------------------------------
# 1. 取引基本表を読み込む（例1〜例5と同じ）
# ---------------------------------------------------------------
raw = pd.read_excel(sys.argv[1] if len(sys.argv) > 1 else "000954302.xlsx",
                    header=None, dtype=str)
row_code = raw.iloc[:, 0].str.strip()
col_code = raw.iloc[1, :].str.strip()
row = lambda c: row_code[row_code == c].index[0]
col = lambda c: col_code[col_code == c].index[0]

rows = range(row("011"), row("700"))
cols = range(col("011"), col("700"))
names = raw.iloc[rows, 1].tolist()
codes = raw.iloc[rows, 0].str.strip().tolist()

Z = raw.iloc[rows, cols].astype(float).fillna(0).to_numpy()
X = raw.iloc[rows, col("970")].astype(float).to_numpy()
imports = -raw.iloc[rows, col("870")].astype(float).to_numpy()
domestic = raw.iloc[rows, col("790")].astype(float).to_numpy()
wage = raw.iloc[row("911"), cols].astype(float).fillna(0).to_numpy()
va = raw.iloc[row("960"), cols].astype(float).fillna(0).to_numpy()
household = raw.iloc[rows, col("721")].astype(float).fillna(0).to_numpy().copy()
n = len(X)

# 3EID：部門別CO2（例4・例5と同じ）
eid = pd.read_excel(sys.argv[2] if len(sys.argv) > 2 else "2020IOT_excl_int.xlsx",
                    sheet_name="E", header=None, skiprows=2, dtype={0: str})
eid = eid[eid[0].str.fullmatch(r"\d{6}", na=False)]
eid["code3"] = eid[0].str[:3]
eid["co2"] = eid[5].astype(float) + eid[6].astype(float)
eid["x"] = eid[3].astype(float)
g = eid.groupby("code3")[["co2", "x"]].sum().reindex(codes).fillna(0)
co2 = g["co2"].to_numpy()
x_eid = g["x"].to_numpy()
co2_household = eid.loc[eid["code3"] == "721", "co2"].sum()

# ---------------------------------------------------------------
# 2. 係数をつくる
# ---------------------------------------------------------------
A = np.divide(Z, X, out=np.zeros_like(Z), where=X > 0)
m = np.divide(imports, domestic, out=np.zeros(n), where=domestic > 0)
D = np.eye(n) - np.diag(m)
L = np.linalg.inv(np.eye(n) - D @ A)
v = np.divide(va, X, out=np.zeros(n), where=X > 0)
w = np.divide(wage, X, out=np.zeros(n), where=X > 0)
e = np.divide(co2, x_eid, out=np.zeros(n), where=x_eid > 0)      # t-CO2 / 100万円

burn = [codes.index(c) for c in ["211", "462"]]
e_household = co2_household / household[burn].sum()             # 家庭で燃やす燃料 100万円あたり t-CO2

household[codes.index("553")] = 0
share = household / household.sum()


# ---------------------------------------------------------------
# 3. 1つの部門に需要を与えたときの効果を返す関数
#   例2〜例5の手順をそのまま関数にしたもの
# ---------------------------------------------------------------
def effect(dF, propensity=PROPENSITY):
    direct = D @ dF
    dX = L @ direct
    income1 = w @ dX
    dF2 = propensity * income1 * share
    dX2 = L @ (D @ dF2)
    total = dX + dX2
    co2_1 = e @ dX + e_household * dF[burn].sum()        # 第1次までのCO2（産業＋家庭で燃やす分）
    co2_2 = e @ dX2 + e_household * dF2[burn].sum()      # 第2次（所得→消費）によるCO2
    return {
        "直接効果": direct.sum(),
        "第1次間接": (dX - direct).sum(),
        "第2次間接": dX2.sum(),
        "生産誘発": total.sum(),
        "波及倍率": total.sum() / dF.sum(),
        "粗付加価値": v @ total,
        "雇用者所得": w @ total,
        "CO2": co2_1 + co2_2,               # t-CO2
        "CO2_1": co2_1,
        "CO2_2": co2_2,
        "_total": total,
    }


def one_sector(c, amount=DEMAND, propensity=PROPENSITY):
    dF = np.zeros(n)
    dF[codes.index(c)] = amount
    return effect(dF, propensity)


# ---------------------------------------------------------------
# 4. 分析1：選んだ8部門の比較（100億円ずつ）
# ---------------------------------------------------------------
recs = []
for c, (label, grp) in SELECTED.items():
    r = one_sector(c)
    recs.append({"コード": c, "部門": label, "グループ": grp,
                 "輸入係数": m[codes.index(c)],
                 **{k: r[k] / 100 for k in ["直接効果", "第1次間接", "第2次間接", "生産誘発", "粗付加価値", "雇用者所得"]},
                 "波及倍率": r["波及倍率"], "CO2(t)": r["CO2"],
                 "CO2_第1次まで(t)": r["CO2_1"], "CO2_第2次(t)": r["CO2_2"],
                 "所得1億円あたりCO2(t)": r["CO2"] / (r["雇用者所得"] / 100)})
sel = pd.DataFrame(recs)
pd.set_option("display.width", 200, "display.unicode.east_asian_width", True)
print("【分析1】100億円の需要を与えたときの効果（億円、CO2はt）")
print(sel.drop(columns=["グループ"]).round(2).to_string(index=False))

# ---------------------------------------------------------------
# 5. 分析2：全部門の順位（選び方の偏りがないかの点検）
# ---------------------------------------------------------------
allrec = []
for c in codes:
    if c in EXCLUDE:
        continue
    r = one_sector(c)
    allrec.append({"コード": c, "部門": names[codes.index(c)],
                   "生産誘発": r["生産誘発"] / 100, "波及倍率": r["波及倍率"],
                   "雇用者所得": r["雇用者所得"] / 100, "粗付加価値": r["粗付加価値"] / 100,
                   "CO2(t)": r["CO2"], "所得1億円あたりCO2(t)": r["CO2"] / (r["雇用者所得"] / 100)})
alldf = pd.DataFrame(allrec)
for k, asc in [("生産誘発", False), ("雇用者所得", False), ("CO2(t)", True), ("所得1億円あたりCO2(t)", True)]:
    alldf["順位_" + k] = alldf[k].rank(ascending=asc, method="min").astype(int)
N = len(alldf)
print(f"\n【分析2】全{N}部門の中での順位（1位＝生産誘発・所得は大きい順、CO2は少ない順）")
print(alldf[alldf["コード"].isin(SELECTED)][["コード", "部門", "生産誘発", "順位_生産誘発",
      "雇用者所得", "順位_雇用者所得", "CO2(t)", "順位_CO2(t)", "所得1億円あたりCO2(t)", "順位_所得1億円あたりCO2(t)"]].round(1).to_string(index=False))
print("\n雇用者所得 上位10")
print(alldf.nlargest(10, "雇用者所得")[["部門", "雇用者所得", "生産誘発", "CO2(t)"]].round(1).to_string(index=False))
print("\n所得1億円あたりCO2が少ない 上位10")
print(alldf.nsmallest(10, "所得1億円あたりCO2(t)")[["部門", "所得1億円あたりCO2(t)", "雇用者所得", "CO2(t)"]].round(1).to_string(index=False))
print("\n生産誘発額 上位10")
print(alldf.nlargest(10, "生産誘発")[["部門", "生産誘発", "雇用者所得", "CO2(t)"]].round(1).to_string(index=False))
corr = alldf[["生産誘発", "雇用者所得", "CO2(t)"]].corr(method="spearman")
print("\n順位相関（スピアマン）")
print(corr.round(2).to_string())
# 「所得が上位1/4 かつ CO2が下位1/4」に入る部門
q_inc = alldf["雇用者所得"].quantile(0.75)
q_co2 = alldf["CO2(t)"].quantile(0.25)
both = alldf[(alldf["雇用者所得"] >= q_inc) & (alldf["CO2(t)"] <= q_co2)]
print(f"\n所得が上位25%（≧{q_inc:.1f}億円）かつ CO2が下位25%（≦{q_co2:,.0f}t）の部門：")
print("  " + "、".join(both["部門"]))

# ---------------------------------------------------------------
# 6. 分析3：平均消費性向を変えても順位は変わらないか
# ---------------------------------------------------------------
print("\n【分析3】平均消費性向を変えたときの雇用者所得（億円）とCO2（t）")
sens = []
for p in [0.5, 0.65, 0.8]:
    for c in ["644", "413", "351"]:
        r = one_sector(c, propensity=p)
        sens.append({"消費性向": p, "部門": SELECTED[c][0],
                     "生産誘発": r["生産誘発"] / 100, "雇用者所得": r["雇用者所得"] / 100, "CO2(t)": r["CO2"]})
sens = pd.DataFrame(sens)
print(sens.pivot(index="部門", columns="消費性向", values=["生産誘発", "雇用者所得", "CO2(t)"]).round(1).to_string())

# ---------------------------------------------------------------
# 7. 分析4：13.6兆円を介護に使ったら（例4・例5との比較）
# ---------------------------------------------------------------
BIG = 13.6e6
care_big = one_sector("644", BIG)
print("\n【分析4】13.6兆円を介護サービスの需要に充てた場合（兆円、CO2は万t）")
print(f"  直接効果 {care_big['直接効果']/1e6:.2f}  第1次 {care_big['第1次間接']/1e6:.2f}  "
      f"第2次 {care_big['第2次間接']/1e6:.2f}  生産誘発 {care_big['生産誘発']/1e6:.2f}（倍率 {care_big['波及倍率']:.2f}）")
print(f"  粗付加価値 {care_big['粗付加価値']/1e6:.2f}  雇用者所得 {care_big['雇用者所得']/1e6:.2f}  "
      f"CO2 {care_big['CO2']/1e4:,.0f}万t")
t = care_big["_total"]
print("  生産が増える部門 上位5：" + "、".join(f"{names[i]} {t[i]/1e6:.2f}" for i in np.argsort(-t)[:5]))

# ---------------------------------------------------------------
# 8. 保存
# ---------------------------------------------------------------
os.makedirs(OUT, exist_ok=True)
sel.to_csv(os.path.join(OUT, "result_selected.csv"), index=False, encoding="utf-8-sig")
alldf.to_csv(os.path.join(OUT, "result_all_sectors.csv"), index=False, encoding="utf-8-sig")
sens.to_csv(os.path.join(OUT, "result_sensitivity.csv"), index=False, encoding="utf-8-sig")
pd.DataFrame([{k: (care_big[k] / 1e6 if k not in ("波及倍率", "CO2") else care_big[k])
               for k in care_big if not k.startswith("_")}]).to_csv(
    os.path.join(OUT, "result_care_13.6t.csv"), index=False, encoding="utf-8-sig")
