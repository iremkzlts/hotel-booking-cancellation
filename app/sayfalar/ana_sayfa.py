"""Ana sayfa: uygulamayi ilk kez acan birine projenin ne oldugunu ve sonucunu anlatir."""
import streamlit as st

from gorsel import otel_ciz
from ortak import EK_TESTLER, HUGGING_FACE, REPO, SAYFALAR, binlik, ondalik, oku, yuzde

sonuclar = oku("sonuclar.csv")
test = sonuclar.query("kume == 'test'").set_index("model")
degerlendirme = oku("degerlendirme.csv")
secilen = degerlendirme[degerlendirme["grup"] == "Tum test"].iloc[-1]
iptaller = secilen["yakalanan_iptal"] + secilen["kacan_iptal"]
toplam = iptaller + secilen["yanlis_alarm"] + secilen["dogru_kalan"]
guven = oku("guven_araligi.csv", EK_TESTLER)

# Ust baslik ortada, ana buton buyuk ve okunur lacivert yazili
st.html("""<style>
.ust-baslik {text-align: center; font-size: clamp(2rem, 4.5vw, 3.2rem); font-weight: 700; line-height: 1.15; margin: 0 0 2rem;}
.st-key-ana_buton button {min-height: 3.6rem; padding: 0.6rem 1.6rem; border-radius: 12px;}
.st-key-ana_buton button, .st-key-ana_buton button * {color: #17264D !important; font-size: 1.2rem !important; font-weight: 700 !important;}
</style>""")
st.html('<h1 class="ust-baslik">Otel Rezervasyon İptali Tahmini</h1>')

metin, cizim = st.columns([5, 4], gap="large", vertical_alignment="center")
with metin:
    st.header("Otel rezervasyonu iptal edilecek mi?")
    st.markdown(
        "Portekiz'deki iki otelin **119.208 rezervasyonunun %37'si iptal edilmiş**, bu da yaklaşık "
        "**16,7 milyon euro** kayıp gelir demek. Bu proje, rezervasyon yapıldığı anda bilinen bilgilere "
        "bakarak **iptal riskini önceden tahmin eden** bir model kurar. Otel, riskli rezervasyonlara "
        "hatırlatma gönderebilir veya teyit isteyebilir.")
    with st.container(key="ana_buton"):
        if st.button("Tahmini dene →", type="primary"):
            st.switch_page(SAYFALAR["tahmin"][0])
with cizim:
    st.markdown(otel_ciz(0.37, "City Hotel"), unsafe_allow_html=True)
    st.caption("100 rezervasyondan 37'si iptal ediliyor. Işığı sönük her pencere, gelmeyen bir misafir.")

st.subheader("Model ne kadar başarılı?")
st.write(f"Model, eğitimde hiç görmediği {binlik(toplam)} rezervasyonda test edildi.")
a, b, c, d = st.columns(4)
a.metric("ROC-AUC", ondalik(test.loc["Gradient boosting (ayarli)", "roc_auc"]),
         "Referans: 0,500", delta_color="off", delta_arrow="off",
         help="İptal edenleri etmeyenlerden ayırma başarısı. 0,5 rastgele tahmin, 1 kusursuz ayırma.")
b.metric("Yakalanan iptal", yuzde(secilen["duyarlilik"]),
         f"{binlik(secilen['yakalanan_iptal'])} / {binlik(iptaller)}", delta_color="off", delta_arrow="off",
         help="Duyarlılık (recall): gerçek iptallerin kaçını önceden fark ettik?")
c.metric("Uyarıların isabeti", yuzde(secilen["kesinlik"]), "Kesinlik (precision)", delta_color="off", delta_arrow="off",
         help="Model 'riskli' dediğinde rezervasyonların ne kadarı gerçekten iptal oldu?")
d.metric("F1 skoru", ondalik(secilen["f1"]), "Referans: 0,000", delta_color="off", delta_arrow="off",
         help="Kesinlik ile duyarlılığın dengesi. Herkese 'iptal etmez' diyen referans model 0 alır.")
aciklama = ("Karşılaştırma için **referans model** kullandık: herkese \"iptal etmez\" diyen en basit tahmin. "
            "Bu referans %72,7 doğruluk alır ama tek bir iptal bile yakalayamaz. Modelimiz onu her ölçüde geçiyor.")
if guven is not None:
    auc = guven.set_index("metrik").loc["ROC-AUC"]
    aciklama += (f" Test verisi 1.000 kez yeniden örneklendiğinde ROC-AUC {ondalik(auc['alt_sinir'])} ile "
                 f"{ondalik(auc['ust_sinir'])} arasında kaldı, yani sonuç şansa bağlı değil.")
st.markdown(aciklama)

st.subheader("Proje nasıl kuruldu?")
ADIMLAR = [
    ("Veri", "Otel rezervasyonları (Kaggle), hava durumu (Open-Meteo) ve havalimanı gecikmesi (EUROCONTROL)."),
    ("dbt ile temizleme", "Ham veri staging, intermediate ve mart katmanlarında temizlendi. 13 model, 110 test."),
    ("Dashboard", "Looker Studio'da 4 sayfalık rapor: iptallerin otele, aya, havaya ve gecikmeye göre dağılımı."),
    ("Model", "4 yöntem karşılaştırıldı, en iyisi seçildi ve 10 farklı testle sınandı."),
    ("Canlı uygulama", "Model Streamlit ile yayında. Herkes bir rezervasyon girip tahmin alabilir."),
]
for sutun, (sira, (baslik, metin)) in zip(st.columns(len(ADIMLAR)), enumerate(ADIMLAR, 1)):
    with sutun.container(border=True, height="stretch"):
        st.markdown(f"**{sira}. {baslik}**")
        st.caption(metin)

sol, sag = st.columns(2, gap="large")
with sol:
    st.subheader("Model neye bakıyor?")
    st.markdown(
        "Rezervasyon yapılırken bilinen **19 bilgi**: otel, varış ayı, kaç gün önceden yapıldığı, kişi ve "
        "gece sayısı, fiyat, pazar segmenti, depozito, özel istek sayısı ve misafirin geçmişi.\n\n"
        "Sonucu önceden ele veren bilgiler (rezervasyonun son durumu gibi) **bilerek kullanılmadı**. "
        "Hava durumu ve gecikme de rezervasyon anında bilinmediği için modelde yok, dashboard'da incelendi.")
with sag:
    st.subheader("Neden gradient boosting?")
    st.markdown(
        "Lojistik regresyon, random forest ve gradient boosting aynı veriyle eğitildi. Ayarları aranmış "
        "gradient boosting, **doğrulama verisinde en yüksek ROC-AUC'yi** verdi ve test verisinde de "
        "tutarlı çıktı. Lojistik regresyonu açıkça geçiyor; random forest'a çok yakın, ama dosyası daha "
        "küçük ve tahmini daha hızlı.")

st.subheader("Bu sayfalarda ne var?")
a, b, c = st.columns(3)
for sutun, hedef, metin in [
    (a, "tahmin", "Rezervasyon bilgilerini seçin, hesapla deyin, iptal olasılığını ve nedenlerini görün."),
    (b, "model", "Bütün metrikler, denenen modeller, referans model ve modelin geçtiği testler."),
    (c, "dashboard", "Geçmiş rezervasyonların Looker Studio raporu."),
]:
    with sutun.container(border=True, height="stretch"):
        st.page_link(SAYFALAR[hedef][0], label=f"{SAYFALAR[hedef][1]} →")
        st.caption(metin)

st.caption(f"Kaynak kod, model kartı ve veri sözlüğü: [GitHub]({REPO}) · Model dosyası: [Hugging Face]({HUGGING_FACE}) · "
           "YBS305 İş Zekâsı ve Veri Madenciliği dönem projesi · Esma, Elif, Zehra, İrem")
