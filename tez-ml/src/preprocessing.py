"""Ortak veri hazırlama zinciri.

Tüm adımlar (eksik doldurma, kodlama, ölçekleme) model ile birlikte tek bir Pipeline
içinde çalışır. Böylece her çapraz doğrulama bölmesinde bu adımlar YALNIZCA eğitim
verisinden öğrenilir; test verisinden bilgi sızmaz.
"""
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# Sürekli değişkenler
NUMERIC = ["yas", "bmi", "operasyon_suresi_dk", "irrigasyon_sayisi"]
# Sıralı kategoriler: sayı olarak bırakılır (1<2<3 sırası anlamlı)
ORDINAL = ["oral_hijyen", "pell_sinif", "anatomik_komsuluk"]
# İki değerli değişkenler (0/1 veya K/E)
BINARY = ["cinsiyet", "sigara", "sistemik_hastalik", "kok_morfolojisi", "cene",
          "kemik_kaldirma", "dis_bolme", "kapama"]
# Sırasız, çok kategorili değişkenler
NOMINAL = ["pell_pozisyon", "winter_grup", "flep"]


def build_preprocessor(features, scale=True):
    """features listesindeki değişkenler için hazırlık adımlarını kurar.

    scale=False: ağaç tabanlı modeller için (ölçekleme gerekmez).
    """
    num = [f for f in features if f in NUMERIC + ORDINAL]
    binary = [f for f in features if f in BINARY]
    nominal = [f for f in features if f in NOMINAL]

    num_steps = [("doldur", SimpleImputer(strategy="median"))]
    if scale:
        num_steps.append(("olcekle", StandardScaler()))

    transformers = []
    if num:
        transformers.append(("sayisal", Pipeline(num_steps), num))
    if binary:
        transformers.append(("ikili", Pipeline([
            ("doldur", SimpleImputer(strategy="most_frequent")),
            ("kodla", OneHotEncoder(drop="if_binary", handle_unknown="ignore",
                                    sparse_output=False)),
        ]), binary))
    if nominal:
        transformers.append(("kategorik", Pipeline([
            ("doldur", SimpleImputer(strategy="most_frequent")),
            # 5'ten az görülen kategoriler "nadir" grubunda birleşir
            ("kodla", OneHotEncoder(handle_unknown="infrequent_if_exist",
                                    min_frequency=5, sparse_output=False)),
        ]), nominal))
    return ColumnTransformer(transformers, verbose_feature_names_out=False)


def make_pipeline(features, model, scale=True):
    return Pipeline([("hazirlik", build_preprocessor(features, scale)), ("model", model)])
