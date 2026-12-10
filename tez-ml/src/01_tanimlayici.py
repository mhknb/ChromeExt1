"""Adım 2: Tanımlayıcı istatistik ve tek değişkenli analizler.

Çıktı: outputs/01_tanimlayici_tablolar.xlsx
  - Tablo1_Genel          : Tüm kayıtların özellikleri, takibi tamam / eksik karşılaştırması
  - Tablo2_<sonuç>        : Her sonuç için grupların karşılaştırması (tek değişkenli)
  - Sonuc_Dagilimi        : Sonuçların görülme sıklığı
  - Gunluk_VAS            : Günlere göre ağrı ve ağrı kesici kullanımı

Testler:
  Sürekli değişkenler  -> medyan (ÇAA), Mann-Whitney U
  Kategorik, 2x2       -> n (%), Fisher kesin testi
  Kategorik, büyük tablo -> n (%), Fisher-Freeman-Halton (permütasyonla)
"""
import numpy as np
import pandas as pd
from scipy import stats

from config import (CATEGORICAL, CONTINUOUS, LABELS, OUT_DIR, OUTCOMES, SEED,
                    VALUE_LABELS, VAS_DAYS, load_data)

ANALJ_DAYS = [f"ANALJ_G{i}" for i in range(1, 8)]


def fmt_p(p):
    if pd.isna(p):
        return ""
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def cont_summary(s):
    s = s.dropna()
    if s.empty:
        return ""
    return f"{s.median():.1f} ({s.quantile(.25):.1f}–{s.quantile(.75):.1f})"


def cat_test(table):
    table = table.loc[table.sum(axis=1) > 0, table.sum(axis=0) > 0]
    if table.shape[0] < 2 or table.shape[1] < 2:
        return np.nan, ""
    if table.shape == (2, 2):
        return stats.fisher_exact(table.values)[1], "Fisher"
    res = stats.fisher_exact(
        table.values, method=stats.PermutationMethod(n_resamples=9999, rng=SEED))
    return res.pvalue, "Fisher-Freeman-Halton"


def compare(df, group_col, group_names):
    """group_col'un değerlerine göre (ör. 0/1) tüm değişkenleri karşılaştırır."""
    groups = list(group_names.keys())
    rows = []
    n_row = {"Değişken": "n", "Kategori": "", "Toplam": len(df)}
    for g in groups:
        n_row[group_names[g]] = int((df[group_col] == g).sum())
    rows.append(n_row)

    for v in CONTINUOUS:
        r = {"Değişken": LABELS[v] + ", medyan (ÇAA)", "Kategori": "",
             "Toplam": cont_summary(df[v])}
        parts = [df.loc[df[group_col] == g, v].dropna() for g in groups]
        for g, p in zip(groups, parts):
            r[group_names[g]] = cont_summary(p)
        if all(len(p) > 0 for p in parts):
            r["p"] = fmt_p(stats.mannwhitneyu(*parts).pvalue)
            r["Test"] = "Mann-Whitney U"
        r["Eksik"] = int(df[v].isna().sum())
        rows.append(r)

    for v in CATEGORICAL:
        sub = df[[v, group_col]].dropna()
        tab = pd.crosstab(sub[v], sub[group_col])
        p, test = cat_test(tab)
        rows.append({"Değişken": LABELS[v] + ", n (%)", "Kategori": "", "p": fmt_p(p),
                     "Test": test, "Eksik": int(df[v].isna().sum())})
        for cat in sorted(sub[v].unique(), key=str):
            lab = VALUE_LABELS.get(v, {}).get(cat, cat)
            r = {"Değişken": "", "Kategori": str(lab)}
            tot = (sub[v] == cat).sum()
            r["Toplam"] = f"{tot} ({100 * tot / len(sub):.1f})"
            for g in groups:
                gs = sub[sub[group_col] == g]
                k = (gs[v] == cat).sum()
                r[group_names[g]] = f"{k} ({100 * k / len(gs):.1f})" if len(gs) else ""
            rows.append(r)
    cols = ["Değişken", "Kategori", "Toplam"] + [group_names[g] for g in groups] + ["p", "Test", "Eksik"]
    return pd.DataFrame(rows).reindex(columns=cols).fillna("")


def main():
    OUT_DIR.mkdir(exist_ok=True)
    full = load_data(only_complete_followup=False)
    fu = load_data(only_complete_followup=True)

    sheets = {}
    sheets["Tablo1_Genel"] = compare(
        full, "takip_tamam", {1: "Takip tamam", 0: "Takip eksik"})

    for oc, desc in OUTCOMES.items():
        sheets[f"Tablo2_{oc}"] = compare(fu, oc, {0: "Yok", 1: "Var"})

    dist = []
    for oc, desc in OUTCOMES.items():
        s = fu[oc].dropna()
        dist.append({"Sonuç": desc, "n": len(s), "Var": int(s.sum()),
                     "Oran (%)": round(100 * s.mean(), 1)})
    for c, name in [("alveolit", "Alveolit"), ("enfeksiyon", "Enfeksiyon"),
                    ("parestezi", "Parestezi"), ("kanama", "Kanama"),
                    ("sinus_komplikasyonu", "Sinüs komplikasyonu"),
                    ("diger_komplikasyon", "Diğer komplikasyon")]:
        s = fu[c].dropna()
        dist.append({"Sonuç": name + " (yalnızca tanımlayıcı)", "n": len(s),
                     "Var": int(s.sum()), "Oran (%)": round(100 * s.mean(), 1)})
    sheets["Sonuc_Dagilimi"] = pd.DataFrame(dist)

    daily = pd.DataFrame({
        "Gün": range(1, 8),
        "VAS ortalama": fu[VAS_DAYS].mean().round(2).values,
        "VAS SS": fu[VAS_DAYS].std().round(2).values,
        "VAS medyan": fu[VAS_DAYS].median().values,
        "Ağrı kesici ortalama": fu[ANALJ_DAYS].mean().round(2).values,
        "Ağrı kesici SS": fu[ANALJ_DAYS].std().round(2).values,
    })
    sheets["Gunluk_VAS"] = daily

    out = OUT_DIR / "01_tanimlayici_tablolar.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as w:
        for name, t in sheets.items():
            t.to_excel(w, sheet_name=name[:31], index=False)
    from openpyxl import load_workbook
    from openpyxl.styles import Font, PatternFill
    wb = load_workbook(out)
    for ws in wb:
        ws.freeze_panes = "A2"
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="305496")
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = min(
                45, max(9, max(len(str(c.value or "")) for c in col) + 2))
        for row in ws.iter_rows(min_row=2):
            p = row[[c.value for c in ws[1]].index("p")].value if "p" in [c.value for c in ws[1]] else None
            try:
                if p and (p == "<0.001" or float(p) < 0.05):
                    for c in row:
                        c.font = Font(bold=True)
            except ValueError:
                pass
    wb.save(out)

    # Konsola özet: anlamlı bulgular
    print(f"Toplam kayıt: {len(full)}, takibi tamam: {len(fu)}")
    print(sheets["Sonuc_Dagilimi"].to_string(index=False))
    for name, t in sheets.items():
        if "p" in t.columns:
            sig = t[(t.p != "") & t.p.apply(lambda x: x == "<0.001" or (x != "" and float(x) < 0.05))]
            print(f"\n[{name}] p<0.05:", "yok" if sig.empty else "")
            for _, r in sig.iterrows():
                print("  ", r["Değişken"], "p =", r["p"])
    print("\nKaydedildi:", out)


if __name__ == "__main__":
    main()
