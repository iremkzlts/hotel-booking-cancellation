"""Otel rezervasyon iptali tahmini: model egitimi ve karsilastirma (Bolum 2).

Calistirma (repo ana klasorunden):
    python model/train.py

Girdi : data/processed/marts/mart_model_features.csv (dbt ciktisi)
Cikti : model/iptal_modeli.joblib   secilen model (Streamlit uygulamasi kullanir)
        model/sonuclar.csv          modellerin karsilastirma tablosu
        model/tahminler.csv         dogrulama ve test olasiliklari (degerlendirme icin)
"""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

KLASOR = Path(__file__).resolve().parent
VERI = KLASOR.parent / "data" / "processed" / "marts" / "mart_model_features.csv"
HEDEF = "is_canceled"
TOHUM = 42          # Her calistirmada ayni sonucu almak icin
ZAMAN_SINIRI = "2017-04-01"

# booking_id ve arrival_date bilerek listede YOK: model girdisi degiller.
SAYISAL = [
    "arrival_month", "lead_time", "stays_in_weekend_nights", "stays_in_week_nights",
    "adults", "children", "babies", "is_repeated_guest", "previous_cancellations",
    "previous_bookings_not_canceled", "total_of_special_requests", "adr",
]
KATEGORIK = [
    "hotel", "meal", "market_segment", "distribution_channel",
    "customer_type", "deposit_type", "reserved_room_type",
]
GIRDILER = SAYISAL + KATEGORIK


def modelleri_kur():
    """Karsilastirilacak modeller. Hepsi ayni on islemeyi kullanir."""
    algoritmalar = {
        # Referans: herkese "iptal etmez" der. Gercek modeller bunu gecmeli.
        "Referans (hep iptal degil)": DummyClassifier(strategy="most_frequent"),
        "Lojistik regresyon": LogisticRegression(max_iter=1000),
        "Gradient boosting": HistGradientBoostingClassifier(random_state=TOHUM),
    }
    modeller = {}
    for ad, algoritma in algoritmalar.items():
        on_isleme = ColumnTransformer([
            # Sayilari ayni olcege getirir
            ("sayisal", StandardScaler(), SAYISAL),
            # Metinleri 0/1 sutunlarina cevirir, yeni bir deger gelirse hata vermez
            ("kategorik", OneHotEncoder(handle_unknown="ignore", sparse_output=False), KATEGORIK),
        ])
        modeller[ad] = Pipeline([("on_isleme", on_isleme), ("model", algoritma)])
    return modeller


def olc(gercek, olasilik, esik=0.5):
    tahmin = (olasilik >= esik).astype(int)
    return {
        "dogruluk": accuracy_score(gercek, tahmin),
        "kesinlik": precision_score(gercek, tahmin, zero_division=0),
        "duyarlilik": recall_score(gercek, tahmin, zero_division=0),
        "f1": f1_score(gercek, tahmin, zero_division=0),
        "roc_auc": roc_auc_score(gercek, olasilik),
    }


def main():
    veri = pd.read_csv(VERI, parse_dates=["arrival_date"])
    print(f"Veri: {len(veri):,} rezervasyon, iptal orani %{veri[HEDEF].mean() * 100:.1f}")

    # 1) Veriyi ayir: %60 egitim, %20 dogrulama (model secimi), %20 test (son sinav)
    egitim, kalan = train_test_split(
        veri, test_size=0.4, stratify=veri[HEDEF], random_state=TOHUM)
    dogrulama, test = train_test_split(
        kalan, test_size=0.5, stratify=kalan[HEDEF], random_state=TOHUM)
    print(f"Egitim: {len(egitim):,}  Dogrulama: {len(dogrulama):,}  Test: {len(test):,}")

    # 2) Modelleri egit ve olc
    satirlar = []
    modeller = modelleri_kur()
    for ad, model in modeller.items():
        model.fit(egitim[GIRDILER], egitim[HEDEF])
        for kume_adi, kume in [("dogrulama", dogrulama), ("test", test)]:
            olasilik = model.predict_proba(kume[GIRDILER])[:, 1]
            satirlar.append({"model": ad, "kume": kume_adi, **olc(kume[HEDEF], olasilik)})

    # 3) Modeli DOGRULAMA sonucuna gore sec (test verisi secimde kullanilmaz)
    dogrulama_auc = {s["model"]: s["roc_auc"] for s in satirlar if s["kume"] == "dogrulama"}
    secilen = max(dogrulama_auc, key=dogrulama_auc.get)

    # 4) Zaman testi: gecmisle egit, 2017 Nisan ve sonrasini tahmin et
    gecmis = veri[veri["arrival_date"] < ZAMAN_SINIRI]
    gelecek = veri[veri["arrival_date"] >= ZAMAN_SINIRI]
    for ad, model in modelleri_kur().items():
        model.fit(gecmis[GIRDILER], gecmis[HEDEF])
        olasilik = model.predict_proba(gelecek[GIRDILER])[:, 1]
        satirlar.append({"model": ad, "kume": "zaman testi", **olc(gelecek[HEDEF], olasilik)})

    # 5) Kaydet
    sonuclar = pd.DataFrame(satirlar).sort_values("kume", kind="stable").round(3)
    sonuclar.to_csv(KLASOR / "sonuclar.csv", index=False)

    tahminler = []
    for kume_adi, kume in [("dogrulama", dogrulama), ("test", test)]:
        tahminler.append(pd.DataFrame({
            "booking_id": kume["booking_id"],
            "kume": kume_adi,
            "gercek": kume[HEDEF],
            "olasilik": modeller[secilen].predict_proba(kume[GIRDILER])[:, 1].round(4),
        }))
    pd.concat(tahminler).to_csv(KLASOR / "tahminler.csv", index=False)
    joblib.dump(modeller[secilen], KLASOR / "iptal_modeli.joblib", compress=3)

    print("\n" + sonuclar.to_string(index=False))
    print(f"\nSecilen model: {secilen}")
    print("Kaydedildi: iptal_modeli.joblib, sonuclar.csv, tahminler.csv")


if __name__ == "__main__":
    main()
