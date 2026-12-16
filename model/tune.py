"""Gradient boosting icin ayar (hiperparametre) aramasi.

Calistirma (repo ana klasorunden, 1-2 dakika surebilir):
    python model/tune.py

Rastgele 10 ayar bilesimini SADECE egitim verisinde, 3 katli capraz dogrulamayla dener.
Bulunan en iyi ayarlar train.py icindeki EN_IYI_AYARLAR sozlugune elle yazilmistir.
Cikti: model/ayar_denemeleri.csv
"""
import pandas as pd
from sklearn.model_selection import RandomizedSearchCV

from train import GIRDILER, HEDEF, KLASOR, TOHUM, modelleri_kur, veriyi_ayir, veriyi_oku

SECENEKLER = {
    "model__learning_rate": [0.03, 0.05, 0.1, 0.15],   # her agacin katkisi
    "model__max_iter": [200, 400, 600],                # agac sayisi
    "model__max_leaf_nodes": [15, 31, 63, 127],        # agac buyuklugu
    "model__min_samples_leaf": [10, 20, 50],           # yaprak basina en az kayit
    "model__l2_regularization": [0, 1, 5],             # asiri ogrenmeye karsi fren
}


def main():
    egitim, _, _ = veriyi_ayir(veriyi_oku())
    arama = RandomizedSearchCV(
        modelleri_kur()["Gradient boosting"], SECENEKLER,
        n_iter=10, cv=3, scoring="roc_auc", random_state=TOHUM)
    arama.fit(egitim[GIRDILER], egitim[HEDEF])

    tablo = pd.DataFrame(arama.cv_results_)
    sutunlar = [f"param_{ad}" for ad in SECENEKLER]
    tablo = tablo[sutunlar + ["mean_test_score", "std_test_score"]]
    tablo.columns = [s.replace("param_model__", "") for s in sutunlar] + ["roc_auc_ortalama", "roc_auc_sapma"]
    tablo = tablo.sort_values("roc_auc_ortalama", ascending=False).round(4)
    tablo.to_csv(KLASOR / "ayar_denemeleri.csv", index=False)

    print(tablo.to_string(index=False))
    print("\nEn iyi ayarlar:", {k.replace("model__", ""): v for k, v in arama.best_params_.items()})


if __name__ == "__main__":
    main()
