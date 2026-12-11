"""İç içe, tekrarlı çapraz doğrulama ve başarı ölçütleri.

Düzen:
  Dış döngü : 5 parçalı bölme x 10 tekrar (modelin başarısını ölçer)
  İç döngü  : 3 parçalı bölme (her dış eğitim parçasında ayarları seçer, ROC-AUC'ye göre)
  Bölmeler sonuç oranını korur ve aynı hastayı (hasta_kodu) tek parçada tutar.

Ölçütler her tekrarda, 5 test parçasının tahminleri birleştirilerek (88 hastanın
tamamı için birer tahmin) hesaplanır. Trismus gibi nadir sonuçlarda bir test parçasında
yalnızca ~3 vaka olduğundan, parça bazında hesaplamak çok oynak sonuç verir.
Rapor: 10 tekrarın ortalaması ve en düşük–en yüksek değeri, ayrıca 10 tekrarın
ortalama tahminleri üzerinden bootstrap %95 güven aralığı.
"""
import warnings

import numpy as np
import pandas as pd
from sklearn.base import clone
from scipy.stats import rankdata
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold

from config import SEED

N_OUTER, N_REPEATS, N_INNER = 5, 10, 3
THRESHOLD = 0.5  # sınıf ağırlıklı modellerde 0.5 eşiği dengeli bir başlangıçtır


def _auc(y, p):
    """ROC-AUC (Mann-Whitney sıra formülü; sklearn roc_auc_score ile aynı sonuç, daha hızlı)."""
    n1 = y.sum()
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return np.nan
    r = rankdata(p)
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def _ap(y, p):
    """Ortalama kesinlik / PR-AUC (sklearn average_precision_score ile aynı tanım)."""
    order = np.argsort(-p, kind="mergesort")
    ps, ys = p[order], y[order]
    last = np.r_[np.where(np.diff(ps))[0], len(ps) - 1]  # her farklı eşiğin son indeksi
    tp = np.cumsum(ys)[last]
    fp = (last + 1) - tp
    if tp[-1] == 0:
        return 0.0
    prec = tp / (tp + fp)
    rec = tp / tp[-1]
    return float(np.sum(np.diff(np.r_[0, rec]) * prec))


def compute_metrics(y, prob, threshold=THRESHOLD):
    y = np.asarray(y).astype(int)
    prob = np.asarray(prob, dtype=float)
    pred = (prob >= threshold).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum())
    tn = int(((pred == 0) & (y == 0)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    spec = tn / (tn + fp) if (tn + fp) else np.nan
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    return {
        "accuracy": (tp + tn) / len(y),
        "balanced_accuracy": np.nanmean([rec, spec]),
        "precision": prec,
        "recall": rec,
        "specificity": spec,
        "f1": 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0,
        "roc_auc": _auc(y, prob),
        "pr_auc": _ap(y, prob),
        "brier": float(np.mean((prob - y) ** 2)),
    }


def bootstrap_ci(y, prob, n_boot=1000, seed=SEED):
    rng = np.random.default_rng(seed)
    y = np.asarray(y)
    rows = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(y), len(y))
        if len(set(y[idx])) < 2:
            continue
        rows.append(compute_metrics(y[idx], prob[idx]))
    b = pd.DataFrame(rows)
    return b.quantile(0.025), b.quantile(0.975)


def nested_cv(pipeline, param_grid, X, y, groups):
    """İç içe CV. Dönüş: tekrar bazında ölçütler, dış-parça tahminleri, seçilen ayarlar."""
    y = np.asarray(y).astype(int)
    oof = np.full((N_REPEATS, len(y)), np.nan)
    chosen = []
    for r in range(N_REPEATS):
        outer = StratifiedGroupKFold(N_OUTER, shuffle=True, random_state=SEED + r)
        for k, (tr, te) in enumerate(outer.split(X, y, groups)):
            model = clone(pipeline)
            if param_grid:
                inner = StratifiedGroupKFold(N_INNER, shuffle=True, random_state=SEED + 100 * r + k)
                search = GridSearchCV(model, param_grid, scoring="roc_auc", cv=inner,
                                      n_jobs=-1, error_score=np.nan)
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    search.fit(X.iloc[tr], y[tr], groups=groups.iloc[tr])
                model = search.best_estimator_
                chosen.append({"tekrar": r, "parca": k, **search.best_params_})
            else:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    model.fit(X.iloc[tr], y[tr])
            oof[r, te] = model.predict_proba(X.iloc[te])[:, 1]

    per_repeat = pd.DataFrame([compute_metrics(y, oof[r]) for r in range(N_REPEATS)])
    per_repeat.insert(0, "tekrar", range(1, N_REPEATS + 1))
    return per_repeat, oof, pd.DataFrame(chosen)


def bootstrap_ci_repeats(y, oof, n_boot=1000, seed=SEED):
    """Her bootstrap örneğinde ölçüt 10 tekrarın her biri için hesaplanıp ortalanır.
    Böylece güven aralığı, raporlanan ortalama ile aynı büyüklüğü ölçer."""
    rng = np.random.default_rng(seed)
    y = np.asarray(y).astype(int)
    rows = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(y), len(y))
        if len(set(y[idx])) < 2:
            continue
        rows.append(pd.DataFrame([compute_metrics(y[idx], oof[r, idx])
                                  for r in range(oof.shape[0])]).mean())
    b = pd.DataFrame(rows)
    return b.quantile(0.025), b.quantile(0.975)


def summarize(per_repeat, y, oof):
    """Her ölçüt için: ortalama, tekrarlar arası aralık, bootstrap %95 GA."""
    lo, hi = bootstrap_ci_repeats(y, oof)
    out = {}
    for m in per_repeat.columns.drop("tekrar"):
        s = per_repeat[m]
        out[m] = s.mean()
        out[m + "_GA"] = f"{lo[m]:.2f}–{hi[m]:.2f}"
        out[m + "_aralik"] = f"{s.min():.2f}–{s.max():.2f}"
    return out
