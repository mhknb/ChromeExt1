"""Adım 3+: Modellerin iç içe çapraz doğrulama ile değerlendirilmesi.

Kullanım:
  python 02_modelleme.py                                   # models.py'deki tüm modeller
  python 02_modelleme.py --models "Lojistik Regresyon"     # yalnızca seçilenler
  python 02_modelleme.py --tag lojistik                    # çıktı dosyasının adı

Her sonuç (şiddetli ağrı, geç ağrı, trismus) x her değişken seti
(Model A: ameliyat öncesi, Model B: tüm değişkenler) x her model için çalışır.

Çıktılar (outputs/):
  02_sonuclar_<tag>.xlsx : Özet tablo, tekrar bazında ölçütler, seçilen ayarlar,
                           lojistik regresyon için odds oranları
  oof/<sonuç>_<set>_<model>.csv : Dış-parça tahminleri (grafikler için, sonraki adımlar)
"""
import argparse
import re
import time
import warnings

import numpy as np
import pandas as pd

from config import (ALL_FEATURES, OUT_DIR, OUTCOMES, PREOP_FEATURES, METRICS,
                    load_data)
from evaluation import nested_cv, summarize, N_OUTER, N_REPEATS
from models import MODELS
from preprocessing import make_pipeline

FEATURE_SETS = {"A_ameliyat_oncesi": PREOP_FEATURES, "B_tum_degiskenler": ALL_FEATURES}


def slug(s):
    s = s.lower().translate(str.maketrans("çğıöşü", "cgiosu"))
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def odds_ratios(pipe, grid_choice, X, y):
    """Tüm veriyle, en sık seçilen ayarlarla lojistik regresyon kurar.
    Odds oranı: sürekli/sıralı değişkenlerde 1 standart sapma artış için,
    kategoriklerde referans kategoriye göre."""
    p = pipe.set_params(**grid_choice)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        p.fit(X, y)
    names = p.named_steps["hazirlik"].get_feature_names_out()
    coef = p.named_steps["model"].coef_.ravel()
    return pd.DataFrame({"degisken": names, "katsayi": coef.round(3),
                         "odds_orani": np.exp(coef).round(2)}).sort_values(
        "katsayi", key=abs, ascending=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=list(MODELS))
    ap.add_argument("--tag", default="tum_modeller")
    args = ap.parse_args()

    df = load_data(only_complete_followup=True)
    (OUT_DIR / "oof").mkdir(parents=True, exist_ok=True)
    summary, repeats, params, ors = [], [], [], []

    for oc in OUTCOMES:
        d = df[df[oc].notna()]
        y = d[oc].astype(int)
        for fs_name, feats in FEATURE_SETS.items():
            X = d[feats]
            for mname in args.models:
                spec = MODELS[mname]
                t0 = time.time()
                pipe = make_pipeline(feats, spec["model"], scale=spec["scale"])
                per_rep, oof, chosen = nested_cv(pipe, spec["grid"], X, y, d["hasta_kodu"])
                s = summarize(per_rep, y, oof)
                row = {"sonuc": oc, "degisken_seti": fs_name, "model": mname,
                       "n": len(y), "olay": int(y.sum()), **s,
                       "sure_sn": round(time.time() - t0, 1)}
                summary.append(row)
                per_rep.insert(0, "model", mname)
                per_rep.insert(0, "degisken_seti", fs_name)
                per_rep.insert(0, "sonuc", oc)
                repeats.append(per_rep)
                if not chosen.empty:
                    chosen.insert(0, "model", mname)
                    chosen.insert(0, "degisken_seti", fs_name)
                    chosen.insert(0, "sonuc", oc)
                    params.append(chosen)
                pd.DataFrame(oof.T, index=d["islem_no"],
                             columns=[f"tekrar_{i + 1}" for i in range(oof.shape[0])]).assign(
                    gercek=y.values).to_csv(OUT_DIR / "oof" / f"{oc}_{fs_name}_{slug(mname)}.csv")

                if mname == "Lojistik Regresyon":
                    grid_cols = [c for c in chosen.columns if c.startswith("model__")]
                    best = chosen[grid_cols].astype(str).value_counts().idxmax()
                    best = {c: float(v) for c, v in zip(grid_cols, best)}
                    o = odds_ratios(pipe, best, X, y)
                    o.insert(0, "ayarlar", str(best))
                    o.insert(0, "degisken_seti", fs_name)
                    o.insert(0, "sonuc", oc)
                    ors.append(o)

                print(f"{oc:15s} {fs_name:18s} {mname:26s} AUC={s['roc_auc']:.3f} "
                      f"({s['roc_auc_GA']})  F1={s['f1']:.2f}  Acc={s['accuracy']:.2f}  "
                      f"[{row['sure_sn']} sn]")

    summ = pd.DataFrame(summary)
    # Okunaklı özet: ortalama (%95 GA)
    nice = summ[["sonuc", "degisken_seti", "model", "n", "olay"]].copy()
    for m in METRICS:
        nice[m] = summ.apply(lambda r: f"{r[m]:.2f} ({r[m + '_GA']})", axis=1)

    out = OUT_DIR / f"02_sonuclar_{args.tag}.xlsx"
    info = pd.DataFrame({"Bilgi": [
        f"Dış döngü: {N_OUTER} parça x {N_REPEATS} tekrar; iç döngü: 3 parça (ROC-AUC ile ayar seçimi)",
        "Değerler: 10 tekrarın ortalaması (parantez içinde bootstrap %95 güven aralığı)",
        "Eşik: 0.5 (sınıf ağırlıklı modeller). Eşiğe bağlı ölçütler: accuracy, precision, recall, specificity, f1",
        "Brier skoru: düşük olan daha iyi. Diğer tüm ölçütler: yüksek olan daha iyi",
        "Model A: yalnızca ameliyat öncesi değişkenler. Model B: ameliyat sırasındakiler dahil",
    ]})
    with pd.ExcelWriter(out, engine="openpyxl") as w:
        nice.to_excel(w, sheet_name="Ozet", index=False)
        info.to_excel(w, sheet_name="Aciklama", index=False)
        summ.to_excel(w, sheet_name="Ozet_ayrintili", index=False)
        pd.concat(repeats).round(4).to_excel(w, sheet_name="Tekrar_bazinda", index=False)
        if params:
            pd.concat(params).to_excel(w, sheet_name="Secilen_ayarlar", index=False)
        if ors:
            pd.concat(ors).to_excel(w, sheet_name="Odds_oranlari", index=False)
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
                60, max(9, max(len(str(c.value or "")) for c in col) + 2))
    wb.save(out)
    print("Kaydedildi:", out)


if __name__ == "__main__":
    main()
