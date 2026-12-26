---
library_name: sklearn
license: cc-by-4.0
language:
  - tr
tags:
  - tabular-classification
  - sklearn
  - hotel-booking
pipeline_tag: tabular-classification
metrics:
  - roc_auc
  - precision
  - recall
  - f1
---

# Otel Rezervasyonu İptal Tahmini

Bir otel rezervasyonunun **iptal edilip edilmeyeceğini**, rezervasyon yapıldığı anda bilinen 19 bilgiye bakarak tahmin eden model. YBS305 İş Zekâsı ve Veri Madenciliği dersi dönem projesi kapsamında Esma, Elif, Zehra ve İrem tarafından hazırlanmıştır.

- **Canlı uygulama:** https://otel-iptal-tahmini.streamlit.app
- **Kaynak kod, dbt hattı ve dashboard:** https://github.com/iremkzlts/hotel-booking-cancellation
- **Ayrıntılı model kartı:** https://github.com/iremkzlts/hotel-booking-cancellation/blob/main/model/MODEL_KARTI.md

## Dosyalar

| Dosya | İçerik |
|---|---|
| `iptal_modeli.joblib` | scikit-learn Pipeline: ön işleme (ölçekleme, one-hot) + HistGradientBoostingClassifier |
| `ayarlar.json` | Girdiler, geçerli kategori değerleri, model ayarları, karar eşiği, sürümler ve örnek girdi |
| `esik.json` | Karar eşiği (0,28) |
| `ornek_kullanim.py` | Modeli indirip tahmin yapan kısa örnek |

## Kullanım

```python
import joblib, pandas as pd
from huggingface_hub import hf_hub_download

model = joblib.load(hf_hub_download("ElifUyr/otel-iptal-tahmini", "iptal_modeli.joblib"))
olasilik = model.predict_proba(pd.DataFrame([rezervasyon_bilgileri]))[:, 1]
iptal_riski = olasilik >= 0.28
```

Modeli eğitimdeki sürümle açın: `scikit-learn==1.10.0`. Girdilerin adları ve geçerli değerleri `ayarlar.json` dosyasındadır. joblib dosyaları açılırken kod çalıştırabilir, yalnızca güvendiğiniz kaynaktan indirin.

## Veri

[Hotel Booking Demand](https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand) veri seti (Antonio, Almeida ve Nunes, 2019, *Data in Brief*). Portekiz'deki bir şehir oteli ve bir tatil oteline ait 2015-2017 rezervasyonları. dbt ile temizlendi, birebir aynı 32.238 satır çıkarıldı. Kalan 86.970 rezervasyon %60 eğitim, %20 doğrulama, %20 test olarak bölündü. İptal oranı %27,3.

Rezervasyonun son durumu, atanan oda, değişiklik sayısı gibi sonucu önceden ele veren bilgiler kullanılmadı. Misafirin ülkesi ayrımcılık riski nedeniyle modele alınmadı.

## Sonuçlar (test verisi, 17.394 rezervasyon)

| Model | Doğruluk | Kesinlik | Duyarlılık | F1 | ROC-AUC |
|---|---|---|---|---|---|
| **Gradient boosting, ayarlı (bu model)** | 0,799 | 0,694 | 0,473 | 0,563 | **0,818** |
| Random forest | 0,800 | 0,715 | 0,445 | 0,549 | 0,816 |
| Gradient boosting, varsayılan | 0,798 | 0,695 | 0,464 | 0,556 | 0,812 |
| Lojistik regresyon | 0,775 | 0,689 | 0,323 | 0,440 | 0,767 |
| Referans: herkese "iptal etmez" | 0,727 | 0 | 0 | 0 | 0,500 |

Tablo 0,50 eşiğindedir. Model **0,28 eşiğiyle** kullanılır: iptallerin %70,1'ini yakalar (duyarlılık), uyarıların %54,8'i isabetlidir (kesinlik), F1 0,615.

Ek testler: 5 katlı çapraz doğrulama ROC-AUC 0,822 ± 0,006, 1.000 kez yeniden örneklemede %95 aralık 0,810-0,825, 5 farklı bölmede 0,819-0,826. Geçmişle eğitilip Nisan 2017 sonrası tahmin edildiğinde ROC-AUC 0,754'e düşer; gerçek kullanımda bu değere yakın başarı beklenmelidir.

## Sınırlılıklar ve etik

- Veri 2015-2017 yıllarına ve iki otele aittir, iptal oranı yıllar içinde artmıştır. Model düzenli olarak yeniden eğitilmelidir.
- Tahmin bir uyarıdır. Rezervasyon yalnızca buna bakılarak reddedilmemeli veya farklı fiyatlandırılmamalıdır.
- Veride kişisel bilgi yoktur. Gerçek müşteri verisiyle kullanımda KVKK yükümlülükleri ayrıca değerlendirilmelidir.
