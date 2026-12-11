"""Adım 6: Risk faktörlerinin önem dereceleri.

Modeller: Lojistik Regresyon, Rastgele Orman, XGBoost (lineer + iki ağaç tabanlı topluluk).
Ayarlar: iç içe çapraz doğrulamada en sık seçilen ayarlar (02_sonuclar_klasik_modeller.xlsx).
Sonuçlar: şiddetli ağrı ve trismus. 3. gün ağrısında hiçbir model şanstan iyi olmadığı için
önem analizi anlamlı değildir ve yapılmaz.

1) Permütasyon önemi (tüm modeller için ortak ölçü)
   5 parçalı bölme x 10 tekrar. Her bölmede model eğitim parçasıyla kurulur; test
   parçasında her değişkenin değerleri karıştırılır ve AUC'deki düşüş ölçülür
   (10 karıştırma ortalaması). Düşüş büyükse değişken önemlidir; 0 civarı = katkı yok.
   Kararlılık: her bölmedeki önem sırası; ortalama sıra ve "ilk 3'te olma" yüzdesi.

2) SHAP (tüm veriyle kurulan modelde, her değişkenin tahmine katkısının yönü ve büyüklüğü)
   Kategorik değişkenlerin alt kategorilerine ait SHAP değerleri toplanarak
   değişken düzeyinde özetlenir.

Çıktılar: outputs/05_risk_faktorleri.xlsx, outputs/sekiller/onem_*.png, shap_*.png
"""
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.base import clone
from sklearn.inspection import permutation_importance
from sklearn.model_selection import StratifiedGroupKFold

from config import (ALL_FEATURES, LABELS, OUT_DIR, OUTCOMES, PREOP_FEATURES, SEED,
                    load_data)
from evaluation import N_OUTER, N_REPEATS
from models import MODELS
from preprocessing import make_pipeline

warnings.filterwarnings("ignore")
FEATURE_SETS = {"A_ameliyat_oncesi": PREOP_FEATURES, "B_tum_degiskenler": ALL_FEATURES}
OUTCOMES_USED = ["siddetli_agri", "trismus"]
MODELS_USED = ["Lojistik Regresyon", "Rastgele Orman", "XGBoost"]
FIG = OUT_DIR / "sekiller"


def chosen_params(sel, oc, fs, model):
    d = sel[(sel.sonuc == oc) & (sel.degisken_seti == fs) & (sel.model == model)]
    cols = [c for c in d.columns if c.startswith("model__") and d[c].notna().any()]
    best = d[cols].astype(str).value_counts().idxmax()
    out = {}
    for c, v in zip(cols, best):
        v = float(v) if v not in ("nan", "None") else None
        if v is not None and v.is_integer() and ("depth" in c or "leaf" in c or "child" in c):
            v = int(v)
        out[c] = v
    return out


def orig_name(col, feats):
    """Dönüştürülmüş sütun adını (ör. winter_grup_Vertikal) özgün değişkene eşler."""
    match = [f for f in feats if col == f or col.startswith(f + "_")]
    return max(match, key=len)


def permutation_cv(pipe, X, y, groups, feats):
    rows = []
    for r in range(N_REPEATS):
        cv = StratifiedGroupKFold(N_OUTER, shuffle=True, random_state=SEED + r)
        for k, (tr, te) in enumerate(cv.split(X, y, groups)):
            m = clone(pipe).fit(X.iloc[tr], y[tr])
            pi = permutation_importance(m, X.iloc[te], y[te], scoring="roc_auc",
                                        n_repeats=10, random_state=SEED + r * 10 + k, n_jobs=-1)
            imp = pd.Series(pi.importances_mean, index=feats)
            rank = imp.rank(ascending=False, method="average")  # eşitlikte ortalama sıra
            for f in feats:
                rows.append({"tekrar": r, "parca": k, "degisken": f,
                             "onem": imp[f], "sira": rank[f]})
    df = pd.DataFrame(rows)
    s = df.groupby("degisken").agg(
        onem_ort=("onem", "mean"), onem_ss=("onem", "std"),
        pozitif_yuzde=("onem", lambda x: 100 * (x > 0).mean()),
        ort_sira=("sira", "mean"),
        ilk3_yuzde=("sira", lambda x: 100 * (x <= 3).mean()))
    return s.sort_values("onem_ort", ascending=False)


def shap_values(pipe, X, model_name):
    """Tüm veriyle kurulan modelde SHAP değerleri (dönüştürülmüş sütunlar düzeyinde)."""
    m = clone(pipe).fit(X, y_global)
    pre = m.named_steps["hazirlik"]
    Xt = pd.DataFrame(pre.transform(X), columns=pre.get_feature_names_out())
    est = m.named_steps["model"]
    if model_name == "Lojistik Regresyon":
        sv = shap.LinearExplainer(est, Xt).shap_values(Xt)
    elif model_name == "XGBoost":
        sv = shap.TreeExplainer(est.estimator_).shap_values(Xt)  # log-odds ölçeğinde
    else:
        sv = shap.TreeExplainer(est).shap_values(Xt)
        sv = sv[..., 1] if np.ndim(sv) == 3 else sv[1]
    return np.asarray(sv), Xt


def nice(f):
    return LABELS.get(f, f)


def main():
    global y_global
    df = load_data()
    sel = pd.read_excel(OUT_DIR / "02_sonuclar_klasik_modeller.xlsx", "Secilen_ayarlar")
    perm_rows, shap_rows, params_rows = [], [], []

    for oc in OUTCOMES_USED:
        y = df[oc].astype(int).values
        y_global = y
        fig, axes = plt.subplots(2, 3, figsize=(17, 11))
        for i, (fs, feats) in enumerate(FEATURE_SETS.items()):
            X = df[feats]
            for j, mname in enumerate(MODELS_USED):
                spec = MODELS[mname]
                prm = chosen_params(sel, oc, fs, mname)
                pipe = make_pipeline(feats, spec["model"], spec["scale"]).set_params(**prm)
                params_rows.append({"sonuc": oc, "degisken_seti": fs, "model": mname, "ayarlar": str(prm)})

                s = permutation_cv(pipe, X, y, df["hasta_kodu"], feats)
                s.insert(0, "model", mname)
                s.insert(0, "degisken_seti", fs)
                s.insert(0, "sonuc", oc)
                perm_rows.append(s.reset_index())
                print(f"{oc} {fs} {mname}: ilk 3 ->",
                      ", ".join(f"{nice(f)} ({v:.3f})" for f, v in s.onem_ort.head(3).items()))

                ax = axes[i, j]
                ss = s.sort_values("onem_ort")
                ax.barh([nice(f) for f in ss.index], ss.onem_ort, xerr=ss.onem_ss / np.sqrt(N_OUTER * N_REPEATS),
                        color=np.where(ss.onem_ort > 0, "#305496", "#bbbbbb"), capsize=2)
                ax.axvline(0, color="k", lw=0.8)
                ax.set_title(f"{mname} – {'Model A' if fs.startswith('A') else 'Model B'}", fontsize=10)
                ax.set_xlabel("AUC'deki ortalama düşüş (± SH)")
                ax.tick_params(axis="y", labelsize=8)

                # SHAP
                sv, Xt = shap_values(pipe, X, mname)
                # Değişken düzeyinde: alt kategorilerin SHAP değerleri hasta bazında toplanır
                per_var = pd.DataFrame(sv, columns=Xt.columns).T.groupby(
                    [orig_name(c, feats) for c in Xt.columns]).sum().T
                mean_abs = per_var.abs().mean().sort_values(ascending=False)
                for f, v in mean_abs.items():
                    shap_rows.append({"sonuc": oc, "degisken_seti": fs, "model": mname,
                                      "degisken": f, "ort_mutlak_shap": round(v, 4),
                                      "shap_sira": int(list(mean_abs.index).index(f) + 1)})
                if np.abs(sv).sum() > 0:
                    plt.figure()
                    shap.summary_plot(sv, Xt, feature_names=[c.replace("_", " ") for c in Xt.columns],
                                      show=False, max_display=12, plot_size=(8, 6))
                    plt.title(f"SHAP – {OUTCOMES[oc]}\n{mname}, {'Model A' if fs.startswith('A') else 'Model B'}", fontsize=9)
                    plt.tight_layout()
                    plt.savefig(FIG / f"shap_{oc}_{fs}_{mname.replace(' ', '_')}.png", dpi=200)
                    plt.close()
        fig.suptitle(f"Permütasyon önemi – {OUTCOMES[oc]}", fontsize=12)
        fig.tight_layout()
        fig.savefig(FIG / f"onem_{oc}.png", dpi=200)
        plt.close(fig)

    perm = pd.concat(perm_rows).rename(columns={"index": "degisken"})
    perm["degisken_adi"] = perm.degisken.map(nice)
    for c in ["onem_ort", "onem_ss"]:
        perm[c] = perm[c].round(4)
    for c in ["pozitif_yuzde", "ort_sira", "ilk3_yuzde"]:
        perm[c] = perm[c].round(1)
    shp = pd.DataFrame(shap_rows)
    shp["degisken_adi"] = shp.degisken.map(nice)

    # Hiçbir şey öğrenmemiş modeller (tüm önemler 0: model herkese aynı riski veriyor)
    bos = perm.groupby(["sonuc", "degisken_seti", "model"]).onem_ort.apply(lambda x: (x.abs() < 1e-9).all())
    perm["model_ogrenemedi"] = perm.set_index(["sonuc", "degisken_seti", "model"]).index.map(bos).astype(bool)
    shp = shp.merge(bos.rename("model_ogrenemedi").reset_index(), on=["sonuc", "degisken_seti", "model"])
    print("Öğrenemeyen modeller:", [k for k, v in bos.items() if v])

    # Modeller arası uzlaşı: öğrenebilen modellerin ortak sıralaması
    cons = perm[~perm.model_ogrenemedi].groupby(["sonuc", "degisken_seti", "degisken_adi"]).agg(
        ort_sira_3model=("ort_sira", "mean"),
        ilk3_ort_yuzde=("ilk3_yuzde", "mean"),
        pozitif_onem_model_sayisi=("onem_ort", lambda x: int((x > 0).sum())),
        model_sayisi=("onem_ort", "size")).reset_index().sort_values(
        ["sonuc", "degisken_seti", "ort_sira_3model"])

    out = OUT_DIR / "05_risk_faktorleri.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as w:
        cons.round(1).to_excel(w, sheet_name="Uzlasi_ozet", index=False)
        perm[["sonuc", "degisken_seti", "model", "degisken_adi", "onem_ort", "onem_ss",
              "pozitif_yuzde", "ort_sira", "ilk3_yuzde", "model_ogrenemedi"]].to_excel(w, sheet_name="Permutasyon", index=False)
        shp[["sonuc", "degisken_seti", "model", "degisken_adi", "ort_mutlak_shap", "shap_sira", "model_ogrenemedi"]].to_excel(
            w, sheet_name="SHAP", index=False)
        pd.DataFrame(params_rows).to_excel(w, sheet_name="Kullanilan_ayarlar", index=False)
        pd.DataFrame({"Bilgi": [
            "onem_ort: değişken karıştırıldığında test AUC'sindeki ortalama düşüş (50 bölme). 0 civarı = katkı yok; negatif = gürültü",
            "pozitif_yuzde: önemin 0'dan büyük olduğu bölmelerin yüzdesi (kararlılık)",
            "ort_sira / ilk3_yuzde: bölmeler arasında önem sırası ve ilk 3'te yer alma yüzdesi (kararlılık)",
            "Uzlasi_ozet: öğrenebilen modellerin (LR, RF, XGBoost) ortak sıralaması; model_sayisi kaç modelin dahil olduğunu gösterir",
            "model_ogrenemedi=True: model çapraz doğrulamada hiçbir değişken kullanmadı (herkese aynı risk); ortak sıralamaya dahil edilmedi",
            "SHAP: tüm veriyle kurulan modelde, değişkenin tahmine ortalama mutlak katkısı (kategoriklerde alt kategoriler toplanmıştır)",
            "XGBoost SHAP değerleri log-odds ölçeğinde, Rastgele Orman olasılık ölçeğinde; modeller arası büyüklükler doğrudan karşılaştırılamaz, sıralar karşılaştırılabilir",
            "3. gün ağrısı: hiçbir model şanstan iyi olmadığı için önem analizi yapılmadı",
        ]}).to_excel(w, sheet_name="Aciklama", index=False)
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
                70, max(9, max(len(str(c.value or "")) for c in col) + 2))
    wb.save(out)
    print(cons.round(1).to_string(index=False))
    print("Kaydedildi:", out)


if __name__ == "__main__":
    main()
