"""Çalışmanın sabit ayarları: veri yolu, sonuç tanımları, değişken listeleri, başarı ölçütleri.

Sonuç tanımları analizden ÖNCE sabitlenir; sonuçlara bakılarak değiştirilmez.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "AYBERK_TEZ_temiz_anonim.xlsx"
OUT_DIR = ROOT / "outputs"
SEED = 42

VAS_DAYS = [f"VAS_G{i}" for i in range(1, 8)]

# --- Sonuç (hedef) değişkenleri -------------------------------------------
OUTCOMES = {
    "siddetli_agri": "Şiddetli ağrı (7 gün içinde herhangi bir gün VAS ≥ 7)",  # ANA SONUÇ
    "gec_agri": "3. günde süren ağrı (VAS_G3 ≥ 4)",
    "trismus": "Trismus",
}
PRIMARY_OUTCOME = "siddetli_agri"

# --- Açıklayıcı değişkenler -----------------------------------------------
CONTINUOUS = ["yas", "bmi", "operasyon_suresi_dk", "irrigasyon_sayisi"]
CATEGORICAL = [
    "cinsiyet", "sigara", "sistemik_hastalik", "oral_hijyen", "pell_sinif",
    "pell_pozisyon", "winter_grup", "kok_morfolojisi", "anatomik_komsuluk",
    "cene", "flep", "kemik_kaldirma", "dis_bolme", "kapama",
]

# Model A: ameliyattan önce bilinenler (karar destek aracı)
PREOP_FEATURES = [
    "yas", "cinsiyet", "bmi", "sigara", "sistemik_hastalik", "oral_hijyen",
    "pell_sinif", "pell_pozisyon", "winter_grup", "kok_morfolojisi",
    "anatomik_komsuluk", "cene",
]
# Model B: Model A + ameliyat sırasında ortaya çıkanlar
INTRAOP_FEATURES = [
    "operasyon_suresi_dk", "flep", "kemik_kaldirma", "dis_bolme",
    "irrigasyon_sayisi", "kapama",
]
ALL_FEATURES = PREOP_FEATURES + INTRAOP_FEATURES

LABELS = {
    "yas": "Yaş (yıl)", "bmi": "BMI (kg/m²)", "operasyon_suresi_dk": "Operasyon süresi (dk)",
    "irrigasyon_sayisi": "İrrigasyon (şırınga)", "cinsiyet": "Cinsiyet", "sigara": "Sigara",
    "sistemik_hastalik": "Sistemik hastalık", "oral_hijyen": "Oral hijyen",
    "pell_sinif": "Pell-Gregory sınıf", "pell_pozisyon": "Pell-Gregory pozisyon",
    "winter_grup": "Winter sınıflaması", "kok_morfolojisi": "Kök morfolojisi",
    "anatomik_komsuluk": "Anatomik komşuluk", "cene": "Çene", "flep": "Flep tasarımı",
    "kemik_kaldirma": "Kemik kaldırma", "dis_bolme": "Diş bölme", "kapama": "Kapama",
}
VALUE_LABELS = {
    "cinsiyet": {"K": "Kadın", "E": "Erkek"},
    "sigara": {0: "Hayır", 1: "Evet"}, "sistemik_hastalik": {0: "Yok", 1: "Var"},
    "oral_hijyen": {1: "İyi", 2: "Orta", 3: "Kötü"},
    "kok_morfolojisi": {0: "Normal", 1: "Dilasere"},
    "anatomik_komsuluk": {0: "Belirgin uzaklık", 1: "Yakın komşuluk", 2: "Projeksiyon/kortikal kayıp"},
    "cene": {1: "Maksilla", 2: "Mandibula"},
    "flep": {0: "Sulküler", 1: "Envelope (distal uzantı)", 2: "Vertikal insizyonlu"},
    "kemik_kaldirma": {0: "Hayır", 1: "Evet"}, "dis_bolme": {0: "Hayır", 1: "Evet"},
    "kapama": {1: "Primer", 2: "Sekonder"},
}

# --- Başarı ölçütleri (her model için raporlanır) --------------------------
METRICS = [
    "accuracy",          # Doğruluk: doğru tahminlerin oranı
    "balanced_accuracy", # Dengeli doğruluk: iki sınıfın duyarlılık ortalaması
    "precision",         # Kesinlik: "riskli" denenlerin ne kadarı gerçekten riskli
    "recall",            # Duyarlılık: gerçek risklilerin ne kadarı yakalandı
    "specificity",       # Özgüllük: risksizlerin ne kadarı doğru ayrıldı
    "f1",                # Kesinlik ve duyarlılığın dengesi
    "roc_auc",           # Ayırt etme gücü (ANA ÖLÇÜT)
    "pr_auc",            # Kesinlik-duyarlılık eğrisi altı alan (dengesiz sonuçlar için)
    "brier",             # Olasılık tahminlerinin hatası (düşük = iyi)
]


def load_data(only_complete_followup: bool = True) -> pd.DataFrame:
    """Temiz veriyi okur, türetilmiş değişkenleri ve sonuçları ekler."""
    df = pd.read_excel(DATA_FILE, sheet_name="Veri")

    # Winter: az görülen kategoriler birleştirilir (distoangular 3, bukkolingual 1)
    df["winter_grup"] = df["winter"].replace({"Distoangular": "Diğer", "Bukkolingual": "Diğer"})

    vas = df[VAS_DAYS]
    has_vas = vas.notna().any(axis=1)
    df["siddetli_agri"] = np.where(has_vas, (vas.max(axis=1) >= 7).astype(float), np.nan)
    df["gec_agri"] = np.where(df["VAS_G3"].notna(), (df["VAS_G3"] >= 4).astype(float), np.nan)

    if only_complete_followup:
        df = df[df["takip_tamam"] == 1].copy()
    return df
