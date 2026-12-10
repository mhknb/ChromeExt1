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
from sklearn.metrics import (accuracy_score, average_precision_score,
                             balanced_accuracy_score, brier_score_loss,
                             confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold

from config import SEED

N_OUTER, N_REPEATS, N_INNER = 5, 10, 3
THRESHOLD = 0.5  # sınıf ağırlıklı modellerde 0.5 eşiği dengeli bir başlangıçtır


def compute_metrics(y, prob, threshold=THRESHOLD):
    y = np.asarray(y).astype(int)
    pred = (prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "accuracy": accuracy_score(y, pred),
        "balanced_accuracy": balanced_accuracy_score(y, pred),
        "precision": precision_score(y, pred, zero_division=0),
        "recall": recall_score(y, pred, zero_division=0),
        "specificity": tn / (tn + fp) if (tn + fp) else np.nan,
        "f1": f1_score(y, pred, zero_division=0),
        "roc_auc": roc_auc_score(y, prob) if len(set(y)) > 1 else np.nan,
        "pr_auc": average_precision_score(y, prob),
        "brier": brier_score_loss(y, prob),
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
