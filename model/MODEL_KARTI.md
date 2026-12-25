# Model Kartı: Otel Rezervasyon İptali Tahmini

## Özet

| Madde | Bilgi |
|---|---|
| Görev | İkili sınıflandırma: rezervasyon iptal edilecek mi? (`is_canceled`) |
| Seçilen model | Ayarlanmış gradient boosting (scikit-learn `HistGradientBoostingClassifier`) |
| Girdi | Rezervasyon anında bilindiği kabul edilen 19 bilgi |
| Çıktı | 0 ile 1 arasında iptal olasılığı |
| Karar eşiği | 0,28 (olasılık 0,28 ve üstündeyse "iptal riski var") |
| Hazırlayanlar | Esma (model verisi), Elif (eğitim), Zehra (değerlendirme ve model kartı) |
| Ders | YBS305 İş Zekâsı ve Veri Madenciliği, 2026-2027 Güz |

## Amaç ve kullanım

Otelin iptal riski yüksek rezervasyonları önceden görmesine yardım eder. Otel bu rezervasyonlara hatırlatma mesajı gönderebilir veya teyit isteyebilir.

**Uygun olmayan kullanımlar:**
- Rezervasyonu otomatik reddetmek veya iptal etmek
- Müşteriye tahmine göre farklı fiyat ya da daha kötü koşul sunmak
- Bu iki otel dışındaki otellerde, yeniden eğitip sınamadan kullanmak

## Veri

- **Kaynak:** Hotel Booking Demand (Antonio, de Almeida ve Nunes, 2019). Portekiz'de bir şehir oteli ve bir tatil oteli, varış tarihi Temmuz 2015 - Ağustos 2017.
- **Model tablosu:** `mart_model_features`, 86.970 kopyasız rezervasyon, iptal oranı %27,3.
- **Bölme:** %60 eğitim, %20 doğrulama (model ve eşik seçimi), %20 test (son ölçüm).
- Sütunların ve dışarıda bırakılanların gerekçeleri [veri sözlüğünün 6. bölümündedir](../process/hotel_booking_cleaning/VERI_SOZLUGU.md#6-bölüm-2-model-için-notlar).

## Model seçimi

Üç algoritma ve bir referans karşılaştırıldı. Seçim doğrulama ROC-AUC değerine göre yapıldı.

| Model | Doğrulama ROC-AUC | Test ROC-AUC |
|---|---|---|
| Referans (hep "iptal değil") | 0,500 | 0,500 |
| Lojistik regresyon | 0,768 | 0,767 |
| Random forest | 0,820 | 0,816 |
| Gradient boosting | 0,814 | 0,812 |
| **Gradient boosting (ayarlı)** | **0,822** | **0,818** |

## Karar eşiği

Model bir olasılık verir. Eşik, "hangi olasılıktan sonra riskli diyelim?" sorusunun cevabıdır. Eşik doğrulama verisinde F1 değerini en yüksek yapan nokta olarak seçildi, test verisi bu seçimde kullanılmadı.

| Test verisi (17.394 rezervasyon) | Eşik 0,50 | **Eşik 0,28** |
|---|---|---|
| Yakalanan iptal | 2.246 (%47,3) | **3.329 (%70,1)** |
| Kaçan iptal | 2.504 | **1.421** |
| Yanlış alarm | 988 | **2.746** |
| Doğruluk | %79,9 | **%76,0** |
| Kesinlik | %69,4 | **%54,8** |
| F1 | 0,563 | **0,615** |

Eşiği düşürmek daha çok iptal yakalar, karşılığında yanlış alarm artar. Hatırlatma mesajı gibi ucuz bir işlem için bu kabul edilebilir. Her yanlış alarmın maliyeti yüksekse eşik yükseltilmelidir. Otelin gerçek maliyetleri bilinmediği için eşik maliyete göre değil F1'e göre seçildi.

![Karmaşıklık matrisi](karmasiklik_matrisi.png)

## Sonuçların ayrıntısı (eşik 0,28)

| Grup | Doğruluk | Kesinlik | Duyarlılık | F1 | ROC-AUC |
|---|---|---|---|---|---|
| Tüm test | 0,760 | 0,548 | 0,701 | 0,615 | 0,818 |
| City Hotel | 0,751 | 0,569 | 0,723 | 0,637 | 0,818 |
| Resort Hotel | 0,775 | 0,506 | 0,656 | 0,571 | 0,813 |
| Zaman testi | 0,715 | 0,585 | 0,582 | 0,584 | 0,754 |

- **Zaman testi:** Nisan 2017 öncesiyle eğitilip sonrasıyla sınandığında sonuçlar düşüyor. Gerçek kullanımda bu satıra yakın bir başarı beklenmelidir.
- **Zaman testinin kontrolü:** Yukarıdaki satırda model geçmişle eğitildi, ama ayarlar ve 0,28 eşiği 2017'yi de içeren karışık bölmeyle seçilmişti. Bunun sonucu iyimser gösterip göstermediğini anlamak için bütün seçimler yalnızca Nisan 2017 öncesi veriyle tekrarlandı (`zaman_testi.py`). Aynı ayarlar bulundu, eşik 0,29 çıktı ve ROC-AUC yine 0,754 oldu (F1 0,579). Sonuç bu seçimden etkilenmemiştir.
- **Olasılıklar:** Test verisinde modelin söylediği olasılık, gerçekleşen iptal oranına yakındır (`kalibrasyon.csv`). Örneğin %20-30 aralığında ortalama tahmin %24,6, gerçek oran %24,4.

## Ek testler (`ek_testler.py`)

Tek bir test sonucu şanslı bir bölmeye bağlı olabilir. Bu yüzden model beş ek testten geçirildi. Sonuçlar `model/ek_testler/` klasöründedir ve canlı uygulamanın "Model ve testler" sayfasında gösterilir.

| Test | Soru | Sonuç |
|---|---|---|
| Basit kurallarla karşılaştırma | Model, tek bir bilgiye bakan kurallardan iyi mi? | Sadece "kaç gün önceden" kuralı 0,640, sadece "pazar segmenti" kuralı 0,619 ROC-AUC alıyor. Model 0,818. |
| Güven aralığı | Test sonucu şansa ne kadar bağlı? | Test verisi 1.000 kez yeniden örneklendi. %95 aralık: ROC-AUC 0,810-0,825, duyarlılık 0,687-0,714, F1 0,604-0,626. |
| Model farkı testi | Seçilen model diğerlerinden gerçekten iyi mi? | Lojistik regresyondan (+0,051) ve varsayılan gradient boosting'den (+0,006) belirgin şekilde iyi. Random forest'la farkı (+0,002) belirgin değil. |
| Farklı bölme testi | Veri farklı bölünse sonuç değişir mi? | 5 farklı rastgele bölmede ROC-AUC 0,819-0,826, F1 0,613-0,622. |
| Segment testi | Model her müşteri grubunda çalışıyor mu? | 300'den fazla rezervasyonu olan 20 grubun hepsinde ROC-AUC 0,73'ün üstünde. |

- **Random forest neden seçilmedi?** İki model istatistiksel olarak benzer. Gradient boosting doğrulama verisinde biraz önde olduğu, dosyası daha küçük ve tahmini daha hızlı olduğu için canlı uygulamada o kullanıldı.
- **Zayıf kalan gruplar:** Son dakika (0-6 gün), kurumsal, doğrudan ve acente/tur operatörü rezervasyonlarında iptal oranı düşük (%9-15). Bu gruplarda model yine rastgeleden iyi ayırıyor (ROC-AUC 0,73-0,76), ama iptallerin ancak %17-29'unu yakalıyor. Otel bu gruplarda uyarıya daha az güvenmelidir.
- **En iyi çalıştığı gruplar:** Grup rezervasyonları (ROC-AUC 0,877) ve 180 günden önce yapılan rezervasyonlar (0,834).

## Sınırlılıklar

- Veri 2015-2017 yıllarına ve yalnızca iki otele aittir. Güncel davranışı yansıtmayabilir.
- İptal oranı yıllara göre artmaktadır (2015: %20,0, 2016: %26,3, 2017: %31,8). Model düzenli olarak yeniden eğitilmelidir.
- `adr` ve `total_of_special_requests` rezervasyondan sonra değişmiş olabilir.
- `Non Refund` depozitolu rezervasyonların %94,6'sı iptal görünmektedir. Beklenmedik olan bu durumun nedeni veriden anlaşılamadı.
- Kopya işaretli 32.238 satır çıkarıldı, bir kısmı gerçek ayrı rezervasyonlar olabilir.
- Değişken önemi ilişki gösterir, iptalin nedenini kanıtlamaz.

## Etik ve KVKK

- Veri setinde ad, iletişim bilgisi veya kimlik numarası yoktur. Veriyi yayımlayanlar otel ve müşteri kimliğini gösteren alanları silmiştir.
- Misafirin ülkesi (`country`) milliyete göre ayrım riski nedeniyle modele alınmadı.
- Çocuk ve bebek sayısı modelde yer alır. Tahmin, aileleri dezavantajlı duruma düşürecek bir karar için kullanılmamalıdır.
- Tahmin bir karar değil, uyarıdır. Son kararı otel çalışanı vermelidir.
- Model gerçek müşteri verisiyle kullanılacaksa KVKK kapsamında aydınlatma ve veri güvenliği yükümlülükleri ayrıca değerlendirilmelidir.

## Yeniden üretme

```
pip install -r requirements.txt
python model/train.py
python model/evaluate.py
python model/zaman_testi.py
python model/ek_testler.py
```
