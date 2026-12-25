"""Secilen modelin degerlendirilmesi ve karar esiginin belirlenmesi (Bolum 2).

Calistirma (repo ana klasorunden, once train.py calismis olmali):
    python model/evaluate.py

Girdi : model/tahminler.csv (train.py ciktisi), mart_model_features.csv (otel bilgisi icin)
Cikti : model/kayitli_model/esik.json                 secilen karar esigi (uygulama bunu kullanir)
        model/esik_tablosu.csv          her esikteki olcumler (dogrulama verisi)
        model/degerlendirme.csv         test sonuclari: 0,5 esigi, secilen esik ve otel bazinda
        model/kalibrasyon.csv           soylenen olasilik gercekle uyusuyor mu?
        model/karmasiklik_matrisi.png   test verisinde karmasiklik matrisi
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # grafigi pencere acmadan dosyaya yazar
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix

from train import GIRDILER, HEDEF, VERI, ZAMAN_SINIRI, modelleri_kur, olc, veriyi_oku

KLASOR = Path(__file__).resolve().parent


def olcumler(kume, esik):
    """Bir veri kumesi icin metrikler ve karmasiklik matrisinin dort hucresi."""
    tahmin = (kume["olasilik"] >= esik).astype(int)
    dogru_kalan, yanlis_alarm, kacan_iptal, yakalanan_iptal = confusion_matrix(
        kume["gercek"], tahmin, labels=[0, 1]).ravel()
    return {
        **olc(kume["gercek"], kume["olasilik"], esik),
        "yakalanan_iptal": yakalanan_iptal,
        "kacan_iptal": kacan_iptal,
        "yanlis_alarm": yanlis_alarm,
        "dogru_kalan": dogru_kalan,
    }


def zaman_testi(esik):
    """Gecmisle egit, 2017 Nisan ve sonrasini secilen esikle tahmin et."""
    veri = veriyi_oku()
    gecmis = veri[veri["arrival_date"] < ZAMAN_SINIRI]
    gelecek = veri[veri["arrival_date"] >= ZAMAN_SINIRI]
    model = modelleri_kur()["Gradient boosting (ayarli)"].fit(gecmis[GIRDILER], gecmis[HEDEF])
    return olcumler(pd.DataFrame({
        "gercek": gelecek[HEDEF], "olasilik": model.predict_proba(gelecek[GIRDILER])[:, 1]}), esik)


def kalibrasyon(kume):
    """Model '%30' dediginde gercekten yaklasik %30'u iptal oluyor mu?"""
    aralik = pd.cut(kume["olasilik"], np.arange(0, 1.01, 0.1).round(1), include_lowest=True,
                    labels=[f"%{i * 10}-{i * 10 + 10}" for i in range(10)])
    return kume.groupby(aralik, observed=True).agg(
        rezervasyon=("gercek", "size"), ortalama_tahmin=("olasilik", "mean"),
        gercek_iptal_orani=("gercek", "mean")).round(3).rename_axis("tahmin_araligi").reset_index()


def matris_ciz(sonuc, esik):
    hucreler = np.array([[sonuc["dogru_kalan"], sonuc["yanlis_alarm"]],
                         [sonuc["kacan_iptal"], sonuc["yakalanan_iptal"]]])
    adlar = [["Doğru: iptal değil", "Yanlış alarm"], ["Kaçan iptal", "Yakalanan iptal"]]
    sekil, eksen = plt.subplots(figsize=(6.4, 4.8))
    eksen.imshow(hucreler, cmap="Blues", vmin=0, vmax=hucreler.max() * 1.1)
    for i in range(2):
        for j in range(2):
            sayi = f"{hucreler[i, j]:,}".replace(",", ".")
            renk = "white" if hucreler[i, j] > hucreler.max() * 0.55 else "#222222"
            eksen.text(j, i, f"{sayi}\n{adlar[i][j]}", ha="center", va="center", color=renk, fontsize=12)
    eksen.set_xticks([0, 1], ["İptal değil", "İptal"])
    eksen.set_yticks([0, 1], ["İptal değil", "İptal"])
    eksen.set_xlabel("Modelin tahmini")
    eksen.set_ylabel("Gerçek sonuç")
    eksen.set_title(f"Karmaşıklık matrisi (test verisi, eşik {esik:.2f})".replace("0.", "0,"),
                    loc="left", fontweight="bold")
    eksen.tick_params(length=0)
    eksen.spines[:].set_visible(False)
    sekil.tight_layout()
    sekil.savefig(KLASOR / "karmasiklik_matrisi.png", dpi=150)
    plt.close(sekil)


def main():
    tahminler = pd.read_csv(KLASOR / "tahminler.csv")
    oteller = pd.read_csv(VERI, usecols=["booking_id", "hotel"])
    tahminler = tahminler.merge(oteller, on="booking_id", how="left", validate="one_to_one")
    dogrulama = tahminler[tahminler["kume"] == "dogrulama"]
    test = tahminler[tahminler["kume"] == "test"]

    # 1) Esigi DOGRULAMA verisinde sec: F1'i en yuksek yapan esik
    esikler = [round(e, 2) for e in np.arange(0.10, 0.91, 0.01)]
    tablo = pd.DataFrame([{"esik": e, **olcumler(dogrulama, e)} for e in esikler])
    secilen = float(tablo.loc[tablo["f1"].idxmax(), "esik"])
    tablo.round(3).to_csv(KLASOR / "esik_tablosu.csv", index=False)
    (KLASOR / "kayitli_model" / "esik.json").write_text(json.dumps({"esik": secilen}), encoding="utf-8")

    # 2) Secilen esigi TEST verisinde olc (test, esik seciminde kullanilmadi)
    satirlar = [
        {"grup": "Tum test", "esik": 0.5, **olcumler(test, 0.5)},
        {"grup": "Tum test", "esik": secilen, **olcumler(test, secilen)},
    ]
    for otel, grup in test.groupby("hotel"):
        satirlar.append({"grup": otel, "esik": secilen, **olcumler(grup, secilen)})
    satirlar.append({"grup": "Zaman testi", "esik": secilen, **zaman_testi(secilen)})
    sonuc = pd.DataFrame(satirlar).round(3)
    sonuc.to_csv(KLASOR / "degerlendirme.csv", index=False)
    matris_ciz(satirlar[1], secilen)
    kalibre = kalibrasyon(test)
    kalibre.to_csv(KLASOR / "kalibrasyon.csv", index=False)

    print("Dogrulama verisinde bazi esikler")
    print(tablo[tablo["esik"].isin([0.2, 0.3, 0.4, 0.5, 0.6, secilen])].round(3).to_string(index=False))
    print(f"\nSecilen esik: {secilen:.2f}")
    print("\nTest sonuclari")
    print(sonuc.to_string(index=False))
    print("\nOlasiliklar gercekle uyusuyor mu? (test)")
    print(kalibre.to_string(index=False))
    print("\nCikti dosyalari model/ klasorune kaydedildi.")


if __name__ == "__main__":
    main()
