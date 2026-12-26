# Otel İptal Projesi: dbt Projesi

Kaggle "Hotel Booking Demand" verisini temizleyen, hava durumu ve havalimanı gecikme verisiyle birleştirip analize hazırlayan dbt (DuckDB) projesi.

## Veri kaynakları

| Kaynak | Dosya |
|---|---|
| Kaggle Hotel Booking Demand (119.390 rezervasyon, 2015-2017) | `data/raw/hotel_booking/hotel_bookings.csv` |
| Open-Meteo günlük hava durumu (Faro, Lizbon) | `data/raw/open_meteo/` |
| EUROCONTROL havalimanı gecikmeleri (2015-2017) | `data/raw/eurocontrol/` |

**Varsayım:** Veri setinde otel konumu yazmıyor. Resort Hotel'in Algarve'de (Faro), City Hotel'in Lizbon'da olduğu kabul edildi. Hava ve havalimanı verisi bu eşleştirmeyle bağlanıyor.

## Model katmanları

| Katman | Model | Ne yapar |
|---|---|---|
| staging | `stg_hotel_bookings` | Ham otel CSV'sini okur, temizler, tarih ve `booking_id` üretir |
| staging | `stg_weather` | Faro ve Lizbon günlük hava durumunu okur, otel ile eşleştirir |
| staging | `stg_eurocontrol` | Faro (LPFR) ve Lizbon (LPPT) havalimanı gecikmelerini okur |
| intermediate | `int_hotel_bookings_flagged` | Birebir aynı satırları `is_duplicate` ile işaretler |
| marts | `dim_date` | Tarih boyut tablosu |
| marts | `fct_bookings` | Rezervasyon, hava durumu ve havalimanı verisini birleştiren ana tablo |
| marts | `mart_monthly_cancellations` | Aylık iptal özeti |
| marts | `mart_weather_cancellations` | Hava durumuna göre iptal özeti |
| marts | `mart_flight_delay_cancellations` | Havalimanı gecikmesine göre iptal özeti |
| marts | `mart_airport_delays` | Havalimanı gecikme özeti |
| marts | `mart_yearly_delays` | Yıllık gecikme özeti |
| marts | `mart_airport_monthly_delay` | Havalimanı gecikmelerinin aylık özeti |
| marts | `mart_model_features` | Bölüm 2 iptal tahmin modelinin eğitim tablosu |

Staging, intermediate ve mart katmanları ayrı klasörlerdedir: `models/staging`, `models/intermediate`, `models/marts`.

## Çalıştırma

```
pip install dbt-duckdb
cd process/hotel_booking_cleaning
dbt run
dbt test
dbt docs generate
dbt docs serve
```

## dbt docs

Model ilişkileri ve sütun açıklamaları dbt docs ile görülebilir (`dbt docs generate`, `dbt docs serve`). Kurulum yapmadan bakmak için [docs/dbt_docs.html](../../docs/dbt_docs.html) dosyasını indirip tarayıcıda açın. Projenin akış şeması (lineage graph):

![dbt lineage graph](../../dashboard/dbt_lineage.png)

## Temizlik kararları (otel verisi)

| Karar | Gerekçe |
|---|---|
| `NULL` yazan hücreler gerçek boş değere çevrildi | Ham dosyada boş değerler metin olarak yazılmış |
| Yıl, ay adı ve günden `arrival_date` üretildi | Ham veride tarih üç ayrı sütunda |
| `booking_id` ham CSV'deki satır numarasıyla üretildi | Ham veride kimlik yok. Satır çıkarılsa bile numaralar değişmez |
| Boş `children` değerleri 0 yapıldı | 4 satırda boş, çocuk yok kabul edildi |
| `adr` negatif olan 1 satır çıkarıldı (rezervasyon 14970, -6,38) | Negatif günlük fiyat anlamsız |
| Yetişkin, çocuk ve bebek toplamı 0 olan 180 satır çıkarıldı | Misafirsiz rezervasyon anlamsız |
| `adr` değeri 1000'in üzerinde olan 1 satır çıkarıldı (5400) | Gerçek dışı fiyat, kaybedilen gelir toplamlarını şişiriyordu |
| Birebir aynı 32.238 satır silinmedi, `is_duplicate` ile işaretlendi | Kimlik sütunu olmadığı için gerçek kopya oldukları kesin değil |
| `reservation_status` ve `reservation_status_date` modelde kullanılmayacak | İptal sonucunu doğrudan ele verir (veri sızıntısı) |

Satır sayısı: 119.390 ham satırdan 1 negatif fiyatlı, 180 misafirsiz ve 1 uç fiyatlı satır çıkarılınca **119.208** satır kalır. İptal oranı tüm satırlarda %37,1, kopya işaretli satırlar çıkarılınca %27,3.

## Testler

`dbt build` ile çalışır, projede toplam **110 test** vardır ve hepsi geçer. Testler iki gruba ayrılır.

**Yapı testleri** (şema dosyalarında, 91 test): Bir sütunun dolu, benzersiz veya izin verilen değerlerden biri olduğunu kontrol eder. Örneğin `booking_id` benzersiz ve dolu, `hotel` iki değerden biri, `is_canceled` 0 veya 1. Ham veri kaynakları `models/staging/_sources.yml` içinde tanımlıdır ve kaynak düzeyinde 11 test içerir.

**İş kuralı ve tutarlılık testleri** (`tests/` klasöründe, 19 test): Tek sütuna değil, verinin anlamına ve tablolar arasındaki ilişkiye bakar. Her dosyanın başında neyi neden kontrol ettiği yazar.

| Test | Neyi kontrol eder? |
|---|---|
| `is_kurali_iptal_durumu_tutarli` | İptal bayrağı, rezervasyonun son durumuyla (iptal / gelmedi) çelişmiyor |
| `is_kurali_gece_ve_misafir_toplami` | Toplam gece ve toplam misafir, kaynak sütunların toplamına eşit |
| `is_kurali_gelir_hesabi` | Gelir = fiyat × gece; gerçekleşen + kayıp gelir = toplam gelir (dashboard'daki 16,7 milyon euro) |
| `birlestirme_satir_cogaltmiyor` | Hava durumu ve uçuş verisi eklenirken satır çoğalmıyor, kaybolmuyor |
| `hava_ve_ucus_verisi_her_rezervasyonda` | Her varış günü için hava durumu ve uçuş kaydı var |
| `takvim_tum_varis_gunlerini_kapsiyor` | Takvim tablosu bütün varış günlerini içeriyor |
| `ozet_tablolar_toplamla_tutarli` | Dashboard'un üç özet tablosunun toplamı ana tabloyla aynı |
| `kopya_isareti_tutarli` | Kopya işareti ile kopya sıra numarası çelişmiyor |
| `oda_degisikligi_isareti_dogru` | Farklı oda verilen rezervasyonlar doğru işaretlenmiş |
| `model_tablosunda_sizinti_yok` | Model tablosunda sonucu ele veren veya rezervasyon anında bilinmeyen sütun yok |
| `model_features_satir_sayisi` | Model tablosu, kopyasız rezervasyon sayısıyla aynı |
| `model_iptal_orani_beklenen_aralikta` | Uyarı: model tablosunda iptal oranı %20-35 arasında (veri değişirse model yeniden eğitilmeli) |
| `eurocontrol_geciken_ucus_toplami_asmaz` | Geciken uçuş sayısı toplam uçuşu geçmiyor |
| `weather_sicaklik_mantikli`, `weather_tekrar_eden_gun_yok` | En düşük sıcaklık en yüksekten büyük değil; her şehir ve gün bir kez var |
| `adr_negatif_olmamali`, `misafirsiz_olmamali`, `mart_negatif_gelir_olmamali`, `mart_iptal_orani_gecerli` | Temizleme kuralları sonraki tablolarda da korunuyor |

Testlerin hatayı gerçekten yakaladığı bilerek bozulmuş veriyle denendi: model tablosuna bir girdi sütunu adı eklendiğinde sızıntı testi, fiyat 1 euro artırıldığında gelir testi, bir otel iki kez eşleştirildiğinde birleştirme testi başarısız oluyor.

dbt testlerine ek olarak model ve uygulama için `tests/` (repo ana klasörü) altında 40 Python testi vardır. İkisi de her değişiklikte GitHub Actions ile otomatik çalışır.

## Belgeler

| Belge | Kapsam |
|---|---|
| [VERI_SOZLUGU.md](VERI_SOZLUGU.md) | Tüm veri kaynakları (otel, hava durumu, havalimanı) ve mart tabloları. Bölüm sorumluları belgenin sonundadır |

Model ve sütun açıklamaları `dbt docs generate` ile de görülebilir.

## Dashboard (Looker Studio)

Rapor: [https://datastudio.google.com/reporting/55dc2678-148c-459a-8ec7-e3a4e050e54b](https://datastudio.google.com/reporting/55dc2678-148c-459a-8ec7-e3a4e050e54b)

### Araç seçimi
Dashboard için Power BI yerine Looker Studio kullanıldı. Gerekçe: ücretsiz olması, tarayıcıdan çalışması, ekip üyelerinin aynı raporu eş zamanlı düzenleyebilmesi ve tek bağlantıyla paylaşılabilmesi.

### Veri kaynakları
dbt ile üretilen mart tabloları (`data/processed/marts/`) CSV olarak Looker Studio'ya yüklendi ve altı ayrı veri kaynağı olarak rapora bağlandı:

| Veri kaynağı | Kullanım |
|---|---|
| `mart_monthly_cancellations` | Genel özet: aylık ve otel bazlı iptal |
| `mart_weather_cancellations` | Hava durumu analizi |
| `mart_flight_delay_cancellations` | Havalimanı gecikmesi analizi |
| `mart_airport_monthly_delay` | Aylık havalimanı gecikmesi grafiği |
| `fct_bookings` | Detay ve ek analizler (119.208 rezervasyon) |
| `dim_date` | Takvim boyutu |

### Ortak alanlar
- `iptal_orani` = `SUM(canceled_bookings) / SUM(total_bookings)`, yüzde türünde. Hazır `cancel_rate` sütununun toplamı veya ortalaması kullanılmaz, çünkü oranların ortalaması yanlış sonuç verir.
- `ay_baslangici`: aylık grafiklerde x ekseni olarak kullanılan tarih alanı.
- Ortalama günlük fiyat, aylık ortalamaların rezervasyon sayısıyla ağırlıklandırılmasıyla hesaplanır: `SUM(avg_adr * total_bookings) / SUM(total_bookings)`. Sonuç dbt ile birebir aynıdır (101,93).
- Rezervasyon Özellikleri sayfasında iptal oranı doğrudan `fct_bookings` tablosundan hesaplanır: `SUM(is_canceled) / COUNT(booking_id)`.

### Rapor yapısı
Rapor dört sayfadan oluşur. Bütün sayfalarda **otel** ve **kopya satırı** (`is_duplicate`) filtreleri, Hava Durumu dışındaki sayfalarda **tarih aralığı** filtresi de bulunur. Hava durumu özet tablosunda tarih sütunu olmadığı için o sayfada tarih filtresi yoktur.

1. **Genel Özet:** toplam rezervasyon (119.208), iptal oranı (%37,1) ve ortalama günlük fiyat (101,93 €) kartları; aylara göre iptal oranı çizgi grafiği; otel bazında iptal oranı ve kaybedilen gelir (€, varsayılan para birimi) çubuk grafikleri. Rakamlar dbt sorgularıyla doğrulanmıştır.
2. **Hava Durumu:** toplam rezervasyon (119.208) ve iptal oranı (%37,08) kartları; varış günü sıcaklık bandına (15 °C altı, 15-20, 20-25, 25 °C ve üstü) ve yağışlı/kuru güne göre iptal oranı, otel bazında. Yağışlı ve kuru günler arasındaki fark küçüktür (City Hotel: yağışlı %40,7, kuru %42,0; Resort Hotel: yağışlı %28,2, kuru %27,7).
3. **Havalimanı Gecikmesi:** gecikme kaydı olan ve olmayan günlerde otel bazında iptal oranı, havalimanı bazında uçuş başına ortalama varış gecikmesi (dakika) ve aylık ortalama günlük toplam gecikme (dakika). Faro (LPFR) verisi seyrek olduğu için yorumlarken dikkatli olunmalıdır.
4. **Rezervasyon Özellikleri:** toplam rezervasyon, iptal oranı, kayıp gelir (16.721.837 €) ve rezervasyonun ortalama kaç gün önceden yapıldığı (104,1 gün) kartları; rezervasyonların son durumunu gösteren halka grafik (konakladı %62,9, iptal etti %36,1, gelmedi %1,0); pazar segmentine göre rezervasyon, iptal, iptal oranı (ısı haritası) ve kayıp gelir tablosu; rezervasyonun varıştan ne kadar önce yapıldığına göre rezervasyon sayısı (çubuk) ve iptal oranı (çizgi) kombine grafiği. İptal oranı 0-6 gün önceden yapılan rezervasyonlarda %9,4 iken 180 gün ve üstünde %56,8'e çıkar. Bu sayfadaki etiketler (rezervasyon durumu, pazar segmenti, süre aralıkları) Looker Studio'da hesaplanmış alanlarla Türkçeleştirilmiştir.

**Sayfa 1: Genel Özet**

![Genel Özet](../../dashboard/sayfa1_genel_ozet.png)

**Sayfa 2: Hava Durumu**

![Hava Durumu](../../dashboard/sayfa2_hava_durumu.png)

**Sayfa 3: Havalimanı Gecikmesi**

![Havalimanı Gecikmesi](../../dashboard/sayfa3_havalimani_gecikmesi.png)

**Sayfa 4: Rezervasyon Özellikleri**

![Rezervasyon Özellikleri](../../dashboard/sayfa4_rezervasyon_ozellikleri.png)

### Paylaşım
Rapor sahibi Elif'tir. Takım üyeleri düzenleyici, bağlantıyı bilen herkes görüntüleyici yetkisine sahiptir.

### Bilinen sınırlar
- Veriler CSV anlık görüntüsüdür. Mart tabloları dbt ile yenilenirse CSV'ler Looker Studio'da yeniden yüklenmelidir.
- Hava durumu ve uçuş gecikmesi rezervasyon anında bilinmez. Bulgular nedensellik değil, ilişki gösterir.
- Havalimanı gecikmesi sayfasında "gecikme kaydı olan" günler neredeyse tamamen City Hotel'e aittir (Resort Hotel için yalnızca 389 rezervasyon). Bu yüzden otel dökümü olmadan yapılan karşılaştırma yanıltıcıdır. Aynı otel içinde gecikme ile iptal oranı arasındaki fark küçüktür (City Hotel: %42,3 ve %41,1).
- "Gecikme kaydı olmayan gün", gecikme olmadığı anlamına gelmez, o gün için EUROCONTROL'de kayıt bulunmadığı anlamına gelir.
- Aylık gecikme grafiği, yalnızca gecikme verisi bulunan günlerin ortalamasını gösterir. Faro'da çoğu ayda en fazla birkaç günlük veri vardır.
- `is_duplicate` filtresi tekrar eden kayıtları ayırmak içindir. Bu kayıtlar silinmemiş, işaretlenmiştir. Filtre boşken iptal oranı %37,1, kopyalar çıkarılınca yaklaşık %27,3'tür.

## Ekip ve görev dağılımı

İkinci aşamanın görev dağılımı [ana README](../../README.md#team-member-contribution) dosyasındadır.

| Kişi | Katkı (birinci aşama) |
|---|---|
| Esma | Otel rezervasyon verisi: dbt staging ve intermediate katmanları, temizlik kararları, testler, veri sözlüğü, bu README, dashboard Genel Özet sayfası |
| Zehra | Hava durumu verisi: `stg_weather`, testler, veri sözlüğü, dashboard Hava Durumu sayfası |
| İrem | EUROCONTROL verisi: `stg_eurocontrol`, havalimanı mart modelleri, veri sözlüğü, repo yönetimi, dashboard Havalimanı Gecikmesi sayfası |
| Elif | Mart katmanı (`dim_date`, `fct_bookings`, özet martlar), mart veri sözlüğü, dashboard kurulumu ve paylaşımı |

## Sınırlılıklar

- Kopya satırların gerçek kopya olup olmadığı veriden anlaşılamıyor.
- Otel konumu varsayıma dayanıyor (Resort Hotel = Faro, City Hotel = Lizbon).
- `adr` için para birimi veri setinde belirtilmemiş, Euro varsayıldı.
- Hava durumu (sıcaklık, yağış, rüzgâr) ve havalimanı gecikmesi varış gününe ait. Rezervasyon yapılırken bilinmiyor, bu yüzden iptal ile ilişkisi nedensel değil, ilişki olarak yorumlanmalı.
- Faro havalimanı için gecikme kayıtları seyrek.
- `reservation_status`, `reservation_status_date` ve onlardan türeyen gelir sütunları (`realized_revenue`, `lost_revenue`) iptal sonucunu ele verir. İkinci aşamadaki tahmin modelinde kullanılmadı.