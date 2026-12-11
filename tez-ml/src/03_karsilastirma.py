"""Adım 4b: Modellerin karşılaştırılması ve grafikler.

02_modelleme.py'nin kaydettiği dış-parça tahminlerini (outputs/oof/) kullanır.

Karşılaştırma: Her modelin AUC'si (10 tekrarın ortalaması) lojistik regresyon ve
referans modelle eşleştirilmiş bootstrap ile karşılaştırılır: aynı bootstrap
örneğinde iki modelin AUC farkı hesaplanır; farkın %95 GA'sı ve iki yönlü p değeri.

Çıktılar (outputs/):
  03_karsilastirma.xlsx
  sekiller/auc_<sonuç>.png        : Modellerin AUC'leri ve %95 GA
  sekiller/roc_<sonuç>_<set>.png  : ROC eğrileri
  sekiller/kalibrasyon_<sonuç>_<set>.png
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config import OUT_DIR, OUTCOMES, SEED
from evaluation import _auc

SETS = {"A_ameliyat_oncesi": "Model A (ameliyat öncesi)", "B_tum_degiskenler": "Model B (tüm değişkenler)"}
COMPARE_TO = ["lojistik_regresyon"]
NAMES = {
    "referans_ortalama_risk": "Referans (ortalama risk)", "lojistik_regresyon": "Lojistik Regresyon",
    "destek_vektor_makinesi": "Destek Vektör Makinesi", "karar_agaci": "Karar Ağacı",
    "yapay_sinir_agi": "Yapay Sinir Ağı", "k_en_yakin_komsu": "K En Yakın Komşu",
    "rastgele_orman": "Rastgele Orman", "xgboost": "XGBoost", "realmlp": "RealMLP",
    "tabm": "TabM", "danets": "DANets",
}


def load_oof(oc, fs):
    out = {}
    for f in sorted((OUT_DIR / "oof").glob(f"{oc}_{fs}_*.csv")):
        key = f.stem[len(f"{oc}_{fs}_"):]
        d = pd.read_csv(f, index_col=0)
        out[key] = d
    return out


def mean_auc(y, P):
    return np.mean([_auc(y, P[:, r]) for r in range(P.shape[1])])


def roc_points(y, p):
    order = np.argsort(-p)
    y = y[order]
    tpr = np.r_[0, np.cumsum(y) / y.sum()]
    fpr = np.r_[0, np.cumsum(1 - y) / (1 - y).sum()]
    return fpr, tpr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n_boot", type=int, default=2000)
    args = ap.parse_args()
    fig_dir = OUT_DIR / "sekiller"
    fig_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    rows, comps = [], []

    for oc, oc_desc in OUTCOMES.items():
        fig_auc, axes_auc = plt.subplots(1, 2, figsize=(12, 5), sharex=True)
        for ax_i, (fs, fs_desc) in enumerate(SETS.items()):
            oof = load_oof(oc, fs)
            if not oof:
                continue
            first = next(iter(oof.values()))
            y = first["gercek"].values.astype(int)
            P = {k: d.drop(columns="gercek").values for k, d in oof.items()}
            n = len(y)

            # Ortak bootstrap örnekleri (eşleştirilmiş karşılaştırma için)
            idxs = [rng.integers(0, n, n) for _ in range(args.n_boot)]
            idxs = [i for i in idxs if 0 < y[i].sum() < n]
            boot = {k: np.array([mean_auc(y[i], p[i]) for i in idxs]) for k, p in P.items()}

            for k, p in P.items():
                auc = mean_auc(y, p)
                rows.append({"sonuc": oc, "degisken_seti": fs, "model": NAMES.get(k, k),
                             "AUC": round(auc, 3),
                             "AUC_GA": f"{np.quantile(boot[k], .025):.2f}–{np.quantile(boot[k], .975):.2f}",
                             # Şansa (AUC=0.5) karşı tek yönlü bootstrap p değeri
                             "sansa_karsi_p": round(max((boot[k] <= 0.5).mean(), 1 / len(idxs)), 3)})
                for ref in COMPARE_TO:
                    if ref == k or ref not in P or k == "referans_ortalama_risk":
                        continue
                    diff = boot[k] - boot[ref]
                    p_val = min(1.0, 2 * min((diff <= 0).mean(), (diff >= 0).mean()))
                    comps.append({"sonuc": oc, "degisken_seti": fs, "model": NAMES.get(k, k),
                                  "karsilastirilan": NAMES.get(ref, ref),
                                  "AUC_farki": round(auc - mean_auc(y, P[ref]), 3),
                                  "fark_GA": f"{np.quantile(diff, .025):.2f}–{np.quantile(diff, .975):.2f}",
                                  "p": round(p_val, 3)})

            # AUC grafiği
            ax = axes_auc[ax_i]
            res = pd.DataFrame([r for r in rows if r["sonuc"] == oc and r["degisken_seti"] == fs])
            res["lo"] = res.AUC_GA.str.split("–").str[0].astype(float)
            res["hi"] = res.AUC_GA.str.split("–").str[1].astype(float)
            res = res.sort_values("AUC")
            ax.errorbar(res.AUC, res.model, xerr=[res.AUC - res.lo, res.hi - res.AUC],
                        fmt="o", color="#305496", capsize=3)
            ax.axvline(0.5, color="grey", ls="--", lw=1)
            ax.set_title(fs_desc)
            ax.set_xlabel("ROC-AUC (%95 GA)")
            ax.set_xlim(0.2, 1.0)

            # ROC eğrileri
            fig, ax = plt.subplots(figsize=(6, 6))
            for k, p in P.items():
                if k == "referans_ortalama_risk":
                    continue
                fpr, tpr = roc_points(y, p.mean(axis=1))
                ax.plot(fpr, tpr, lw=1.5, label=f"{NAMES.get(k, k)} ({mean_auc(y, p):.2f})")
            ax.plot([0, 1], [0, 1], "k--", lw=1)
            ax.set_xlabel("1 − Özgüllük")
            ax.set_ylabel("Duyarlılık")
            ax.set_title(f"{oc_desc}\n{fs_desc}", fontsize=10)
            ax.legend(fontsize=8, loc="lower right")
            fig.tight_layout()
            fig.savefig(fig_dir / f"roc_{oc}_{fs}.png", dpi=200)
            plt.close(fig)

            # Kalibrasyon (5 risk grubu)
            fig, ax = plt.subplots(figsize=(6, 6))
            for k, p in P.items():
                if k == "referans_ortalama_risk":
                    continue
                m = p.mean(axis=1)
                bins = pd.qcut(m, 5, duplicates="drop")
                g = pd.DataFrame({"p": m, "y": y, "b": bins}).groupby("b", observed=True).mean()
                ax.plot(g.p, g.y, "o-", lw=1.2, label=NAMES.get(k, k))
            ax.plot([0, 1], [0, 1], "k--", lw=1)
            ax.set_xlabel("Tahmin edilen risk (dengeli)")
            ax.set_ylabel("Gözlenen oran")
            ax.set_title(f"Kalibrasyon: {oc_desc}\n{fs_desc}", fontsize=10)
            ax.legend(fontsize=8)
            fig.tight_layout()
            fig.savefig(fig_dir / f"kalibrasyon_{oc}_{fs}.png", dpi=200)
            plt.close(fig)

        fig_auc.suptitle(oc_desc)
        fig_auc.tight_layout()
        fig_auc.savefig(fig_dir / f"auc_{oc}.png", dpi=200)
        plt.close(fig_auc)

    out = OUT_DIR / "03_karsilastirma.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as w:
        pd.DataFrame(rows).sort_values(["sonuc", "degisken_seti", "AUC"], ascending=[True, True, False]).to_excel(
            w, sheet_name="AUC", index=False)
        pd.DataFrame(comps).to_excel(w, sheet_name="Karsilastirma", index=False)
        pd.DataFrame({"Bilgi": [
            "AUC: 10 tekrarın ortalaması; %95 GA: bootstrap (2000 örnek)",
            "sansa_karsi_p: modelin AUC'sinin 0.5'ten (şans) büyük olup olmadığının testi",
            "Referans modelin AUC'si çapraz doğrulamada yapısal olarak 0.5'in biraz altında çıkar; bu yüzden modeller referansa değil 0.5'e karşı test edilir",
            "Karşılaştırma: aynı bootstrap örneklerinde iki modelin AUC farkı (eşleştirilmiş)",
            "p < 0.05 ve fark GA'sı 0'ı içermiyorsa fark anlamlı kabul edilir",
            "Kalibrasyon grafiği 'dengeli' olasılıklarla çizilmiştir (sınıf ağırlıklandırma nedeniyle)",
        ]}).to_excel(w, sheet_name="Aciklama", index=False)
    print(pd.DataFrame(rows).sort_values(["sonuc", "degisken_seti", "AUC"], ascending=[True, True, False]).to_string(index=False))
    c = pd.DataFrame(comps)
    r = pd.DataFrame(rows)
    print("\nŞanstan anlamlı iyi (p<0.05):")
    print(r[r.sansa_karsi_p < 0.05].to_string(index=False) if (r.sansa_karsi_p < 0.05).any() else "yok")
    print("\nLojistik regresyondan anlamlı farklı (p<0.05):")
    print(c[c.p < 0.05].to_string(index=False) if not c.empty and (c.p < 0.05).any() else "yok")
    print("Kaydedildi:", out)


if __name__ == "__main__":
    main()
