"""Modelin ek testleri: tek bir test sonucuna guvenmek yerine modeli farkli acilardan sinar (Bolum 2).

Calistirma (repo ana klasorunden, once train.py calismis olmali, 2-3 dakika surebilir):
    python model/ek_testler.py

Yapilan testler ve ciktilari (model/ek_testler/ klasoru):
    1. referanslar.csv      Model basit tahminlerden ne kadar iyi? (hep "iptal olmaz", tek bilgiye bakan kural)
    2. guven_araligi.csv    Test sonucu sansa ne kadar bagli? (1.000 kez yeniden ornekleme, %95 guven araligi)
    3. model_farki.csv      Secilen model digerlerinden gercekten iyi mi? (ayni orneklerde ROC-AUC farki)
    4. tohum_testi.csv      Veri farkli bolunse sonuc degisir mi? (5 farkli rastgele bolme)
    5. segment_testi.csv    Model her musteri grubunda calisiyor mu? (otel, segment, depozito, sure, mevsim)
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split

from train import GIRDILER, HEDEF, TOHUM, modelleri_kur, olc, veriyi_ayir, veriyi_oku

KLASOR = Path(__file__).resolve().parent
CIKTI = KLASOR / "ek_testler"
SECILEN = "Gradient boosting (ayarli)"
ESIK = 0.28  # evaluate.py ile dogrulama verisinde secildi
TEKRAR = 1000
EN_AZ_GRUP = 300  # bundan kucuk gruplarin sonucu guvenilir olmaz


def referanslar(egitim, test, olasiliklar):
    """Model, en basit tahmin yontemlerini ne kadar geciyor?"""
    y = test[HEDEF]
    satirlar = [{"yontem": "Hep \"iptal olmaz\" (referans)", "roc_auc": 0.5,
                 "aciklama": "Herkese iptal etmez der. Dogrulugu yuksek gorunur ama hic iptal yakalamaz."}]
    # Tek bilgiye bakan kurallar: sadece o sutunun degerine gore siralama
    satirlar.append({"yontem": "Sadece kac gun onceden yapildigina bak", "roc_auc": roc_auc_score(y, test["lead_time"]),
                     "aciklama": "Erken yapilan rezervasyonu daha riskli sayar."})
    segment_orani = egitim.groupby("market_segment")[HEDEF].mean()
    satirlar.append({"yontem": "Sadece pazar segmentine bak",
                     "roc_auc": roc_auc_score(y, test["market_segment"].map(segment_orani).fillna(egitim[HEDEF].mean())),
                     "aciklama": "Her segmentin gecmisteki iptal oranini tahmin olarak kullanir."})
    for ad, olasilik in olasiliklar.items():
        if ad != "Referans (hep iptal degil)":
            satirlar.append({"yontem": ad, "roc_auc": roc_auc_score(y, olasilik), "aciklama": "Makine ogrenmesi modeli"})
    return pd.DataFrame(satirlar).round(3)


def guven_araligi(y, olasilik, rng):
    """Test verisinden 1.000 kez yerine koyarak ornek cek, metriklerin dagilimina bak."""
    y, olasilik = np.asarray(y), np.asarray(olasilik)
    tahmin = (olasilik >= ESIK).astype(int)
    olcumler = {"ROC-AUC": [], "Duyarlilik": [], "Kesinlik": [], "F1": []}
    for _ in range(TEKRAR):
        i = rng.integers(0, len(y), len(y))
        olcumler["ROC-AUC"].append(roc_auc_score(y[i], olasilik[i]))
        olcumler["Duyarlilik"].append(recall_score(y[i], tahmin[i]))
        olcumler["Kesinlik"].append(precision_score(y[i], tahmin[i]))
        olcumler["F1"].append(f1_score(y[i], tahmin[i]))
    tam = {"ROC-AUC": roc_auc_score(y, olasilik), "Duyarlilik": recall_score(y, tahmin),
           "Kesinlik": precision_score(y, tahmin), "F1": f1_score(y, tahmin)}
    return pd.DataFrame([{"metrik": ad, "test_sonucu": tam[ad], "alt_sinir": np.percentile(d, 2.5),
                          "ust_sinir": np.percentile(d, 97.5)} for ad, d in olcumler.items()]).round(3)


def model_farki(y, olasiliklar, rng):
    """Ayni yeniden orneklerde secilen model ile digerleri arasindaki ROC-AUC farki."""
    y = np.asarray(y)
    secilen = np.asarray(olasiliklar[SECILEN])
    farklar = {ad: [] for ad in olasiliklar if ad not in (SECILEN, "Referans (hep iptal degil)")}
    for _ in range(TEKRAR):
        i = rng.integers(0, len(y), len(y))
        auc = roc_auc_score(y[i], secilen[i])
        for ad in farklar:
            farklar[ad].append(auc - roc_auc_score(y[i], np.asarray(olasiliklar[ad])[i]))
    satirlar = []
    for ad, d in farklar.items():
        alt, ust = np.percentile(d, [2.5, 97.5])
        satirlar.append({"karsilastirilan": ad, "roc_auc_farki": np.mean(d), "alt_sinir": alt, "ust_sinir": ust,
                         "sonuc": "Secilen model daha iyi" if alt > 0 else "Fark belirgin degil"})
    return pd.DataFrame(satirlar).round(4)


def tohum_testi(veri):
    """Veriyi 5 farkli rastgele sekilde bol, secilen modeli her seferinde yeniden egit."""
    satirlar = []
    for tohum in [1, 7, 21, 42, 99]:
        egitim, test = train_test_split(veri, test_size=0.2, stratify=veri[HEDEF], random_state=tohum)
        model = modelleri_kur()[SECILEN].fit(egitim[GIRDILER], egitim[HEDEF])
        satirlar.append({"tohum": tohum, **olc(test[HEDEF], model.predict_proba(test[GIRDILER])[:, 1], ESIK)})
    return pd.DataFrame(satirlar).round(3)


def segment_testi(test, olasilik):
    """Model farkli musteri gruplarinda ayni basariyi gosteriyor mu?"""
    test = test.assign(olasilik=np.asarray(olasilik))
    gruplar = {
        "Otel": test["hotel"],
        "Pazar segmenti": test["market_segment"],
        "Musteri tipi": test["customer_type"],
        "Depozito": test["deposit_type"],
        "Kac gun onceden": pd.cut(test["lead_time"], [-1, 6, 29, 89, 179, 999],
                                  labels=["0-6 gun", "7-29 gun", "30-89 gun", "90-179 gun", "180+ gun"]),
        "Mevsim": test["arrival_month"].map({12: "Kis", 1: "Kis", 2: "Kis", 3: "Ilkbahar", 4: "Ilkbahar",
                                              5: "Ilkbahar", 6: "Yaz", 7: "Yaz", 8: "Yaz", 9: "Sonbahar",
                                              10: "Sonbahar", 11: "Sonbahar"}),
    }
    satirlar = []
    for boyut, grup in gruplar.items():
        for deger, parca in test.groupby(grup, observed=True):
            if len(parca) < EN_AZ_GRUP or parca[HEDEF].nunique() < 2:
                continue
            satirlar.append({"boyut": boyut, "grup": deger, "rezervasyon": len(parca),
                             "iptal_orani": parca[HEDEF].mean(), **olc(parca[HEDEF], parca["olasilik"], ESIK)})
    return pd.DataFrame(satirlar).round(3)


def main():
    CIKTI.mkdir(exist_ok=True)
    rng = np.random.default_rng(TOHUM)
    veri = veriyi_oku()
    egitim, _, test = veriyi_ayir(veri)

    print("Modeller egitiliyor (train.py ile ayni bolme)...")
    olasiliklar = {}
    for ad, model in modelleri_kur().items():
        model.fit(egitim[GIRDILER], egitim[HEDEF])
        olasiliklar[ad] = model.predict_proba(test[GIRDILER])[:, 1]

    sonuclar = {
        "referanslar": referanslar(egitim, test, olasiliklar),
        "guven_araligi": guven_araligi(test[HEDEF], olasiliklar[SECILEN], rng),
        "model_farki": model_farki(test[HEDEF], olasiliklar, rng),
        "tohum_testi": tohum_testi(veri),
        "segment_testi": segment_testi(test, olasiliklar[SECILEN]),
    }
    for ad, tablo in sonuclar.items():
        tablo.to_csv(CIKTI / f"{ad}.csv", index=False)
        print(f"\n{ad}\n{tablo.to_string(index=False)}")
    print("\nCikti dosyalari model/ek_testler/ klasorune kaydedildi.")


if __name__ == "__main__":
    main()
