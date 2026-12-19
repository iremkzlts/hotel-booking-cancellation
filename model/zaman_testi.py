"""Bagimsiz zaman testi: ayarlar ve esik de yalnizca gecmis veriyle secilir (Bolum 2).

Calistirma (repo ana klasorunden, 1-2 dakika surebilir):
    python model/zaman_testi.py

evaluate.py'deki zaman testinde model gecmisle egitilir, ama ayarlar ve 0,28 esigi 2017'yi de
iceren karisik bolmeyle secilmisti. Burada her karar Nisan 2017 oncesi veriyle verilir.
Cikti: model/zaman_testi.csv
"""
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.model_selection import RandomizedSearchCV, train_test_split

from train import GIRDILER, HEDEF, KLASOR, TOHUM, ZAMAN_SINIRI, modelleri_kur, olc, veriyi_oku
from tune import SECENEKLER


def main():
    veri = veriyi_oku()
    gecmis = veri[veri["arrival_date"] < ZAMAN_SINIRI]
    gelecek = veri[veri["arrival_date"] >= ZAMAN_SINIRI]
    egitim, dogrulama = train_test_split(
        gecmis, test_size=0.2, stratify=gecmis[HEDEF], random_state=TOHUM)

    # 1) Ayarlari yalnizca gecmis veride ara
    arama = RandomizedSearchCV(
        modelleri_kur()["Gradient boosting"], SECENEKLER,
        n_iter=10, cv=3, scoring="roc_auc", random_state=TOHUM)
    arama.fit(egitim[GIRDILER], egitim[HEDEF])

    # 2) Esigi yalnizca gecmis veride sec (F1'i en yuksek yapan)
    olasilik = arama.predict_proba(dogrulama[GIRDILER])[:, 1]
    esikler = np.arange(0.10, 0.91, 0.01).round(2)
    esik = float(max(esikler, key=lambda e: f1_score(dogrulama[HEDEF], olasilik >= e)))

    # 3) Butun gecmisle egit, hic kullanilmamis gelecekte olc
    model = arama.best_estimator_.fit(gecmis[GIRDILER], gecmis[HEDEF])
    sonuc = olc(gelecek[HEDEF], model.predict_proba(gelecek[GIRDILER])[:, 1], esik)
    tablo = pd.DataFrame([{"esik": esik, "rezervasyon": len(gelecek), **sonuc}]).round(3)
    tablo.to_csv(KLASOR / "zaman_testi.csv", index=False)

    print("Secilen ayarlar:", {k.replace("model__", ""): v for k, v in arama.best_params_.items()})
    print(tablo.to_string(index=False))
    print("\nKaydedildi: model/zaman_testi.csv")


if __name__ == "__main__":
    main()
