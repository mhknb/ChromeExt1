"""Model kayıt listesi: her modelin kendisi, ayar aralığı ve ölçekleme ihtiyacı.

Yeni modeller buraya eklenir; değerlendirme kodu değişmez.

Sınıf dengesizliği: Tüm modeller "dengeli" olasılık üretecek şekilde kurulur, böylece
0.5 eşiği her modelde aynı anlama gelir.
  - class_weight="balanced" destekleyenler (LR, Karar Ağacı, Rastgele Orman) doğrudan.
  - Desteklemeyenler (KNN, YSA, XGBoost) ve olasılığı sonradan kalibre edilen SVM,
    DengeliOlasilik sarmalayıcısı ile: model normal eğitilir, olasılıkları eğitim
    verisindeki sınıf oranına göre düzeltilir (önsel düzeltme). Bu, sınıf ağırlığına
    eşdeğerdir ve AUC'yi değiştirmez.
"""
import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin, clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from config import SEED
from deep_models import DANetClassifier
from pytabkit import RealMLP_TD_Classifier, TabM_D_Classifier


class DengeliOlasilik(ClassifierMixin, BaseEstimator):
    """Olasılıkları eğitim setindeki sınıf oranından arındırır (önsel düzeltme)."""

    def __init__(self, estimator):
        self.estimator = estimator

    def fit(self, X, y):
        self.estimator_ = clone(self.estimator).fit(X, y)
        self.classes_ = self.estimator_.classes_
        self.prior_ = float(np.mean(y))
        return self

    def predict_proba(self, X):
        p = np.clip(self.estimator_.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
        a = p / self.prior_
        b = (1 - p) / (1 - self.prior_)
        q = a / (a + b)
        return np.column_stack([1 - q, q])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


def _g(prefix, grid):
    """Ayar adlarına sarmalayıcı önekini ekler."""
    if isinstance(grid, list):
        return [_g(prefix, g) for g in grid]
    return {f"model__{prefix}{k}": v for k, v in grid.items()}


MODELS = {
    # Referans: herkese eğitim verisindeki ortalama riski verir.
    "Referans (ortalama risk)": {
        "model": DummyClassifier(strategy="prior"),
        "grid": None,
        "scale": True,
    },
    # --- Lineer yöntemler ---------------------------------------------------
    "Lojistik Regresyon": {
        "model": LogisticRegression(solver="saga", class_weight="balanced",
                                    max_iter=10000, random_state=SEED),
        "grid": _g("", {
            "alpha": list(np.logspace(-2, 2, 9)),   # ceza gücü (büyük = daha sade model)
            "l1_ratio": [0.0, 0.5, 1.0],             # 0 = L2 (Ridge), 1 = L1 (Lasso)
        }),
        "scale": True,
    },
    "Destek Vektör Makinesi": {
        "model": DengeliOlasilik(SVC(probability=True, class_weight="balanced",
                                     random_state=SEED)),
        "grid": _g("estimator__", [
            {"kernel": ["linear"], "C": [0.01, 0.1, 1.0]},
            {"kernel": ["rbf"], "C": [0.1, 1.0, 10.0], "gamma": ["scale", 0.01, 0.1]},
        ]),
        "scale": True,
    },
    # --- Lineer olmayan yöntemler -------------------------------------------
    "Karar Ağacı": {
        "model": DecisionTreeClassifier(class_weight="balanced", random_state=SEED),
        "grid": _g("", {"max_depth": [2, 3, 4], "min_samples_leaf": [5, 10]}),
        "scale": False,
    },
    "Yapay Sinir Ağı": {
        "model": DengeliOlasilik(MLPClassifier(max_iter=2000, random_state=SEED)),
        "grid": _g("estimator__", {
            "hidden_layer_sizes": [(8,), (16,), (8, 8)],
            "alpha": [0.01, 0.1, 1.0, 10.0],          # ağırlık cezası (aşırı öğrenmeyi önler)
        }),
        "scale": True,
    },
    "K En Yakın Komşu": {
        "model": DengeliOlasilik(KNeighborsClassifier()),
        "grid": _g("estimator__", {"n_neighbors": [5, 9, 15, 21],
                                   "weights": ["uniform", "distance"]}),
        "scale": True,
    },
    # --- Topluluk yöntemleri ------------------------------------------------
    "Rastgele Orman": {
        "model": RandomForestClassifier(n_estimators=300, class_weight="balanced",
                                        max_features="sqrt", random_state=SEED, n_jobs=1),
        "grid": _g("", {"max_depth": [3, 5, None], "min_samples_leaf": [3, 5, 10]}),
        "scale": False,
    },
    "XGBoost": {
        "model": DengeliOlasilik(XGBClassifier(
            n_estimators=200, subsample=0.8, colsample_bytree=0.8,
            eval_metric="logloss", random_state=SEED, n_jobs=1, verbosity=0)),
        "grid": _g("estimator__", {"max_depth": [2, 3], "learning_rate": [0.03, 0.1],
                                   "min_child_weight": [1, 5]}),
        "scale": False,
    },
    # --- Derin tablo modelleri (yazarların önerdiği varsayılan ayarlar, ayar araması yok) ---
    "RealMLP": {
        "model": DengeliOlasilik(RealMLP_TD_Classifier(random_state=SEED, n_threads=1,
                                                       verbosity=0, device="cpu")),
        "grid": None,
        "scale": True,
    },
    "TabM": {
        "model": DengeliOlasilik(TabM_D_Classifier(random_state=SEED, n_threads=1,
                                                   verbosity=0, device="cpu")),
        "grid": None,
        "scale": True,
    },
    "DANets": {
        "model": DengeliOlasilik(DANetClassifier(random_state=SEED)),
        "grid": None,
        "scale": True,
    },
}
