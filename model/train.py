"""Otel rezervasyon iptali tahmini: model egitimi ve karsilastirma (Bolum 2).

Calistirma (repo ana klasorunden):
    python model/train.py

Girdi : data/processed/marts/mart_model_features.csv (dbt ciktisi)
Cikti : model/kayitli_model/iptal_modeli.joblib   secilen model (Streamlit uygulamasi kullanir)
        model/sonuclar.csv          modellerin karsilastirma tablosu
        model/tahminler.csv         dogrulama ve test olasiliklari (degerlendirme icin)
        model/capraz_dogrulama.csv  5 katli capraz dogrulama sonuclari
        model/degisken_onemi.csv    her girdinin modele katkisi
        model/degisken_onemi.png    ayni bilginin grafigi
"""
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")  # grafigi pencere acmadan dosyaya yazar
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import cross_val_score, train_test_split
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

# model/tune.py ile bulundu (sadece egitim verisi kullanilarak)
EN_IYI_AYARLAR = {
    "learning_rate": 0.03,
    "max_iter": 200,
    "max_leaf_nodes": 127,
    "min_samples_leaf": 20,
    "l2_regularization": 1,
}

# Grafikte gorunecek Turkce adlar
TURKCE = {
    "arrival_month": "Varış ayı", "lead_time": "Kaç gün önceden yapıldığı",
    "stays_in_weekend_nights": "Hafta sonu gecesi", "stays_in_week_nights": "Hafta içi gecesi",
    "adults": "Yetişkin sayısı", "children": "Çocuk sayısı", "babies": "Bebek sayısı",
    "is_repeated_guest": "Tekrar gelen misafir", "previous_cancellations": "Önceki iptaller",
    "previous_bookings_not_canceled": "Önceki iptalsiz rezervasyonlar",
    "total_of_special_requests": "Özel istek sayısı", "adr": "Günlük fiyat",
    "hotel": "Otel", "meal": "Yemek paketi", "market_segment": "Pazar segmenti",
    "distribution_channel": "Dağıtım kanalı", "customer_type": "Müşteri tipi",
    "deposit_type": "Depozito tipi", "reserved_room_type": "Oda tipi",
}


def veriyi_oku():
    return pd.read_csv(VERI, parse_dates=["arrival_date"])


def veriyi_ayir(veri):
    """%60 egitim, %20 dogrulama (model secimi), %20 test (son sinav)."""
    egitim, kalan = train_test_split(
        veri, test_size=0.4, stratify=veri[HEDEF], random_state=TOHUM)
    dogrulama, test = train_test_split(
        kalan, test_size=0.5, stratify=kalan[HEDEF], random_state=TOHUM)
    return egitim, dogrulama, test


def modelleri_kur():
    """Karsilastirilacak modeller. Hepsi ayni on islemeyi kullanir."""
    algoritmalar = {
        # Referans: herkese "iptal etmez" der. Gercek modeller bunu gecmeli.
        "Referans (hep iptal degil)": DummyClassifier(strategy="most_frequent"),
        "Lojistik regresyon": LogisticRegression(max_iter=1000),
        "Random forest": RandomForestClassifier(
            n_estimators=200, min_samples_leaf=3, n_jobs=-1, random_state=TOHUM),
        "Gradient boosting": HistGradientBoostingClassifier(random_state=TOHUM),
        "Gradient boosting (ayarli)": HistGradientBoostingClassifier(
            random_state=TOHUM, **EN_IYI_AYARLAR),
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


def degisken_onemi(model, kume):
    """Bir sutunu karistirinca ROC-AUC ne kadar dusuyor? Cok dusuyorsa o sutun onemlidir."""
    sonuc = permutation_importance(
        model, kume[GIRDILER], kume[HEDEF], scoring="roc_auc", n_repeats=5, random_state=TOHUM)
    tablo = pd.DataFrame({
        "degisken": GIRDILER,
        "roc_auc_dususu": sonuc.importances_mean.round(4),
    }).sort_values("roc_auc_dususu", ascending=False)
    tablo.to_csv(KLASOR / "degisken_onemi.csv", index=False)

    ilk = tablo.head(10).iloc[::-1]
    sekil, eksen = plt.subplots(figsize=(8, 4.8))
    cubuklar = eksen.barh(ilk["degisken"].map(TURKCE), ilk["roc_auc_dususu"], height=0.6, color="#2a78d6")
    eksen.bar_label(cubuklar, labels=[f"{d:.3f}".replace(".", ",") for d in ilk["roc_auc_dususu"]],
                    padding=4, color="#333333")
    eksen.set_title("İptal tahmininde en etkili 10 bilgi", loc="left", fontweight="bold")
    eksen.set_xlabel("Sütun karıştırılınca ROC-AUC'deki düşüş")
    eksen.set_xticks([])
    eksen.tick_params(axis="y", length=0)
    eksen.spines[["top", "right", "bottom"]].set_visible(False)
    eksen.margins(x=0.1)
    sekil.tight_layout()
    sekil.savefig(KLASOR / "degisken_onemi.png", dpi=150)
    plt.close(sekil)
    return tablo


def main():
    veri = veriyi_oku()
    print(f"Veri: {len(veri):,} rezervasyon, iptal orani %{veri[HEDEF].mean() * 100:.1f}")

    # 1) Veriyi ayir
    egitim, dogrulama, test = veriyi_ayir(veri)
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

    # 5) Capraz dogrulama: egitim verisini 5'e bol, her seferinde 1 parcada sina.
    #    Sonuc tek bir sansli bolmeye mi bagli, onu gosterir.
    cd_satirlari = []
    for ad, model in modelleri_kur().items():
        puanlar = cross_val_score(model, egitim[GIRDILER], egitim[HEDEF], cv=5, scoring="roc_auc")
        cd_satirlari.append({"model": ad, "roc_auc_ortalama": puanlar.mean(), "roc_auc_sapma": puanlar.std()})
    capraz = pd.DataFrame(cd_satirlari).round(3)
    capraz.to_csv(KLASOR / "capraz_dogrulama.csv", index=False)

    # 6) Secilen modelde hangi bilgi ne kadar etkili?
    onem = degisken_onemi(modeller[secilen], dogrulama)

    # 7) Kaydet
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
    joblib.dump(modeller[secilen], KLASOR / "kayitli_model" / "iptal_modeli.joblib", compress=3)

    print("\n" + sonuclar.to_string(index=False))
    print("\n5 katli capraz dogrulama (egitim verisi)")
    print(capraz.to_string(index=False))
    print("\nEn etkili 5 bilgi")
    print(onem.head(5).to_string(index=False))
    print(f"\nSecilen model: {secilen}")
    print("Cikti dosyalari model/ klasorune kaydedildi.")


if __name__ == "__main__":
    main()
