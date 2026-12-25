"""Kayitli modelin ayarlar dosyasini yazar: model/kayitli_model/ayarlar.json

Calistirma (repo ana klasorunden, train.py ve evaluate.py calismis olmali):
    python model/ayarlari_kaydet.py

Modeli baska biri kendi verisiyle kullanmak isterse ayni girdileri, ayni kategori degerlerini
ve ayni karar esigini kullanmalidir. Bu dosya bunlari tek yerde toplar. Ayarlar joblib dosyasinin
icinde de var (on isleme ve model tek bir Pipeline olarak kaydedildi), ama joblib acilmadan okunamaz.
"""
import json
from pathlib import Path

import joblib
import sklearn

from train import EN_IYI_AYARLAR, HEDEF, KATEGORIK, SAYISAL, TOHUM

KAYIT = Path(__file__).resolve().parent / "kayitli_model"
ACIKLAMA = {
    "arrival_month": "Varis ayi (1-12)",
    "lead_time": "Rezervasyon varistan kac gun once yapildi",
    "stays_in_weekend_nights": "Hafta sonu gece sayisi",
    "stays_in_week_nights": "Hafta ici gece sayisi",
    "adults": "Yetiskin sayisi",
    "children": "Cocuk sayisi",
    "babies": "Bebek sayisi",
    "is_repeated_guest": "Daha once bu otelde kaldi mi (0/1)",
    "previous_cancellations": "Onceki iptal sayisi",
    "previous_bookings_not_canceled": "Iptal edilmeyen onceki rezervasyon sayisi",
    "total_of_special_requests": "Ozel istek sayisi",
    "adr": "Gunluk ortalama fiyat (EUR)",
    "hotel": "Otel tipi",
    "meal": "Yemek paketi",
    "market_segment": "Pazar segmenti",
    "distribution_channel": "Dagitim kanali",
    "customer_type": "Musteri tipi",
    "deposit_type": "Depozito tipi",
    "reserved_room_type": "Oda tipi kodu",
}


def main():
    model = joblib.load(KAYIT / "iptal_modeli.joblib")
    esik = json.loads((KAYIT / "esik.json").read_text(encoding="utf-8"))["esik"]
    kodlayici = model.named_steps["on_isleme"].named_transformers_["kategorik"]
    olcekleyici = model.named_steps["on_isleme"].named_transformers_["sayisal"]

    ayarlar = {
        "model": "HistGradientBoostingClassifier (scikit-learn Pipeline: on isleme + model)",
        "hedef": f"{HEDEF} (1 = iptal edildi, 0 = iptal edilmedi)",
        "karar_esigi": esik,
        "karar_kurali": f"predict_proba(...)[:, 1] >= {esik} ise 'iptal riski var'",
        "model_ayarlari": EN_IYI_AYARLAR | {"random_state": TOHUM},
        "girdiler": {
            "sayisal": {ad: {"aciklama": ACIKLAMA[ad],
                             "egitim_ortalamasi": round(float(ort), 4),
                             "egitim_standart_sapmasi": round(float(sapma), 4)}
                        for ad, ort, sapma in zip(SAYISAL, olcekleyici.mean_, olcekleyici.scale_)},
            "kategorik": {ad: {"aciklama": ACIKLAMA[ad], "gecerli_degerler": [str(d) for d in degerler]}
                          for ad, degerler in zip(KATEGORIK, kodlayici.categories_)},
        },
        "on_isleme": {
            "sayisal": "StandardScaler (egitim ortalamasi ve sapmasi ile olcekleme)",
            "kategorik": "OneHotEncoder(handle_unknown='ignore'): listede olmayan deger hata vermez, sifir sayilir",
        },
        "egitim_verisi": "mart_model_features (dbt), tekrarlanan kayitlar cikarilmis 86.970 rezervasyon, %60'i egitimde",
        "surumler": {"scikit-learn": sklearn.__version__, "joblib": joblib.__version__},
        "ornek_girdi": {
            "hotel": "City Hotel", "arrival_month": 7, "lead_time": 49, "stays_in_weekend_nights": 1,
            "stays_in_week_nights": 2, "adults": 2, "children": 0, "babies": 0, "is_repeated_guest": 0,
            "previous_cancellations": 0, "previous_bookings_not_canceled": 0, "meal": "BB",
            "market_segment": "Online TA", "distribution_channel": "TA/TO", "customer_type": "Transient",
            "deposit_type": "No Deposit", "reserved_room_type": "A", "total_of_special_requests": 0, "adr": 98.0,
        },
    }
    (KAYIT / "ayarlar.json").write_text(json.dumps(ayarlar, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Yazildi: {KAYIT / 'ayarlar.json'}")


if __name__ == "__main__":
    main()
