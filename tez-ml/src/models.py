"""Model kayıt listesi: her modelin kendisi, ayar aralığı ve ölçekleme ihtiyacı.

Yeni modeller (4. ve 5. adım) buraya eklenir; değerlendirme kodu değişmez.
"""
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression

from config import SEED

MODELS = {
    # Referans: herkese eğitim verisindeki ortalama riski verir.
    # Bir yapay zeka modeli bunu geçemiyorsa işe yaramıyor demektir.
    "Referans (ortalama risk)": {
        "model": DummyClassifier(strategy="prior"),
        "grid": None,
        "scale": True,
    },
    # Cezalandırmalı lojistik regresyon (L2 ile elastic net arası, ceza gücü ayarlanır)
    "Lojistik Regresyon": {
        "model": LogisticRegression(solver="saga", class_weight="balanced",
                                    max_iter=10000, random_state=SEED),
        "grid": {
            "model__alpha": list(np.logspace(-2, 2, 9)),   # ceza gücü (büyük = daha sade model)
            "model__l1_ratio": [0.0, 0.5, 1.0],             # 0 = L2 (Ridge), 1 = L1 (Lasso)
        },
        "scale": True,
    },
}
