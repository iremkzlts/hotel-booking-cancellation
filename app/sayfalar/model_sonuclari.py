"""Model ve testler sayfasi: metrikleri, denenen modelleri, referansi ve modelin gectigi testleri gosterir.

Butun sayilar model/ klasorundeki sonuc dosyalarindan okunur, sayfa hicbir hesabi yeniden yapmaz.
"""
import altair as alt
import pandas as pd
import streamlit as st

from ortak import EK_TESTLER, HUGGING_FACE, MODEL_KLASORU, REPO, binlik, gecis_butonlari, ondalik, oku, yuzde

SARI, MAVI, GRI = "#FFC65C", "#8FB3FF", "#7488C0"
MODEL_ADI = {
    "Referans (hep iptal degil)": "Referans: herkese \"iptal etmez\"",
    "Lojistik regresyon": "Lojistik regresyon",
    "Random forest": "Random forest",
    "Gradient boosting": "Gradient boosting (varsayılan ayarlar)",
    "Gradient boosting (ayarli)": "Gradient boosting, ayarlı (seçilen)",
}
TURKCE = {
    "lead_time": "Kaç gün önceden yapıldığı", "market_segment": "Pazar segmenti",
    "total_of_special_requests": "Özel istek sayısı", "adr": "Günlük fiyat",
    "arrival_month": "Varış ayı", "customer_type": "Müşteri tipi", "hotel": "Otel",
    "deposit_type": "Depozito", "meal": "Yemek", "reserved_room_type": "Oda tipi",
    "stays_in_week_nights": "Hafta içi gece", "stays_in_weekend_nights": "Hafta sonu gece",
    "previous_cancellations": "Önceki iptaller", "distribution_channel": "Dağıtım kanalı",
    "previous_bookings_not_canceled": "Önceki iptalsiz rezervasyonlar", "adults": "Yetişkin",
    "children": "Çocuk", "babies": "Bebek", "is_repeated_guest": "Tekrar gelen misafir",
}
GRUP_ADI = {
    "City Hotel": "Şehir oteli", "Resort Hotel": "Tatil oteli", "Online TA": "Online acente",
    "Offline TA/TO": "Acente / tur operatörü", "Direct": "Doğrudan", "Groups": "Grup",
    "Corporate": "Kurumsal", "Transient": "Bireysel", "Transient-Party": "Bireysel, bağlantılı",
    "Contract": "Sözleşmeli", "No Deposit": "Depozito yok", "Kis": "Kış", "Ilkbahar": "İlkbahar",
    "Yaz": "Yaz", "Sonbahar": "Sonbahar",
}
BOYUT_ADI = {"Otel": "Otel", "Pazar segmenti": "Pazar segmenti", "Musteri tipi": "Müşteri tipi",
             "Depozito": "Depozito", "Kac gun onceden": "Kaç gün önceden", "Mevsim": "Mevsim"}
METRIKLER = {
    "dogruluk": st.column_config.NumberColumn("Doğruluk", format="%.3f"),
    "kesinlik": st.column_config.NumberColumn("Kesinlik", format="%.3f"),
    "duyarlilik": st.column_config.NumberColumn("Duyarlılık", format="%.3f"),
    "f1": st.column_config.NumberColumn("F1", format="%.3f"),
    "roc_auc": st.column_config.NumberColumn("ROC-AUC", format="%.3f"),
    "gini": st.column_config.NumberColumn("Gini", format="%.3f"),
}


def cubuk(tablo, x, y, baslik, renk=SARI, yukseklik=260, alan=None):
    """Yatay cubuk grafik. Etiketler metin renginde, cubugun ucunda."""
    taban = alt.Chart(tablo).encode(
        x=alt.X(x, title=baslik, axis=alt.Axis(grid=False, labels=False, ticks=False)),
        y=alt.Y(y, sort=None, title=None, axis=alt.Axis(labelLimit=260)),
        tooltip=[alt.Tooltip(y, title="Ad"), alt.Tooltip(x, title=baslik, format=".3f")])
    cubuklar = taban.mark_bar(color=renk, cornerRadiusEnd=4, height=16)
    etiket = taban.mark_text(align="left", dx=5, color="#F2F4FA").encode(text=alt.Text(x, format=".3f"))
    return (cubuklar + etiket).properties(height=yukseklik)


sonuclar = oku("sonuclar.csv")
degerlendirme = oku("degerlendirme.csv")
capraz = oku("capraz_dogrulama.csv")
secilen = degerlendirme[degerlendirme["grup"] == "Tum test"].iloc[-1]
ilk_esik = degerlendirme[degerlendirme["grup"] == "Tum test"].iloc[0]
zaman = degerlendirme[degerlendirme["grup"] == "Zaman testi"].iloc[0]
kalibrasyon = oku("kalibrasyon.csv")
kalibrasyon_farki = (kalibrasyon["ortalama_tahmin"] - kalibrasyon["gercek_iptal_orani"]).abs().max() * 100
iptaller = secilen["yakalanan_iptal"] + secilen["kacan_iptal"]
toplam = iptaller + secilen["yanlis_alarm"] + secilen["dogru_kalan"]
ek = {ad: oku(f"{ad}.csv", EK_TESTLER)
      for ad in ["referanslar", "guven_araligi", "model_farki", "tohum_testi", "segment_testi"]}

st.title("Modelimiz ne kadar başarılı?")
st.markdown(
    f"Seçilen model **ayarları aranmış gradient boosting**. Eğitimde hiç görmediği **{binlik(toplam)} "
    f"rezervasyonda** iptallerin **{yuzde(secilen['duyarlilik'])}** kadarını önceden yakaladı. "
    "Sonucun şansa bağlı olmadığını göstermek için modeli aşağıdaki testlerden geçirdik.")

a, b, c, d, e = st.columns(5)
a.metric("ROC-AUC", ondalik(secilen["roc_auc"]), "Referans 0,500", delta_color="off", delta_arrow="off")
b.metric("Gini", ondalik(2 * secilen["roc_auc"] - 1), "Referans 0,000", delta_color="off", delta_arrow="off")
c.metric("Duyarlılık (recall)", ondalik(secilen["duyarlilik"]), "Yakalanan iptal oranı", delta_color="off", delta_arrow="off")
d.metric("Kesinlik (precision)", ondalik(secilen["kesinlik"]), "Uyarıların isabeti", delta_color="off", delta_arrow="off")
e.metric("F1", ondalik(secilen["f1"]), "Referans 0,000", delta_color="off", delta_arrow="off")
st.caption("Duyarlılık, kesinlik ve F1 seçilen karar eşiğinde (0,28) test verisinden hesaplandı.")

with st.expander("Bu metrikler ne anlatıyor?"):
    st.markdown(
        "| Metrik | Ne ölçer? | Bizde |\n|---|---|---|\n"
        f"| **Doğruluk** | Tahminlerin yüzde kaçı doğru? Veri dengesiz olduğu için tek başına yanıltıcı. | {ondalik(secilen['dogruluk'])} |\n"
        f"| **Kesinlik (precision)** | Model \"iptal edecek\" dediğinde ne kadar haklı? | {ondalik(secilen['kesinlik'])} |\n"
        f"| **Duyarlılık (recall)** | Gerçek iptallerin ne kadarını yakaladık? | {ondalik(secilen['duyarlilik'])} |\n"
        f"| **F1** | Kesinlik ile duyarlılığın dengesi (harmonik ortalama). | {ondalik(secilen['f1'])} |\n"
        f"| **ROC-AUC** | Eşikten bağımsız olarak iptal edenleri etmeyenlerden ayırma başarısı. 0,5 rastgele, 1 kusursuz. | {ondalik(secilen['roc_auc'])} |\n"
        f"| **Gini** | ROC-AUC'nin 0-1 ölçeğine çekilmiş hali: 2 × ROC-AUC − 1. Kredi ve risk modellerinde yaygın. | {ondalik(2 * secilen['roc_auc'] - 1)} |")

# 1. Denenen modeller
st.header("1. Hangi modelleri denedik, neden bunu seçtik?")
st.markdown(
    "Dört yöntemi **aynı veriyle, aynı ön işlemeyle** eğittik ve hepsini aynı ölçülerle karşılaştırdık:\n"
    "- **Referans model:** Herkese \"iptal etmez\" der. Hiçbir şey öğrenmez, verideki en sık sonucu tekrarlar. "
    "Bir modelin işe yaradığını söyleyebilmek için onu geçmesi gerekir.\n"
    "- **Lojistik regresyon:** Basit ve yorumlanabilir bir başlangıç modeli.\n"
    "- **Random forest:** Birçok karar ağacının oylaması.\n"
    "- **Gradient boosting:** Ağaçları sırayla, bir öncekinin hatasını düzelterek kurar. Ayrıca ayarlarını aradık.")
tablo = sonuclar.query("kume == 'test'").drop(columns="kume").copy()
tablo["gini"] = 2 * tablo["roc_auc"] - 1
tablo = tablo.merge(capraz, on="model")
tablo["capraz"] = [f"{o:.3f} ± {s:.3f}" for o, s in zip(tablo["roc_auc_ortalama"], tablo["roc_auc_sapma"])]
tablo["model"] = tablo["model"].map(MODEL_ADI)
st.dataframe(tablo.sort_values("roc_auc", ascending=False).drop(columns=["roc_auc_ortalama", "roc_auc_sapma"]),
             hide_index=True, width="stretch", column_config={
                 "model": "Model", **METRIKLER,
                 "capraz": st.column_config.TextColumn("5 katlı çapraz doğrulama ROC-AUC",
                                                       help="Eğitim verisi 5 parçaya bölündü, ortalama ± sapma")})
st.caption("Test verisi, 0,50 eşiğinde. Son sütun eğitim verisinde 5 katlı çapraz doğrulamanın ortalamasıdır. Referans modelin doğruluğu %72,7 görünse de kesinliği, duyarlılığı ve F1'i sıfırdır: "
           "hiç iptal yakalamaz. Bu yüzden modelleri doğruluğa değil ROC-AUC'ye göre seçtik.")
st.markdown(
    "**Neden ayarlı gradient boosting?** Seçimi test verisine bakmadan, **doğrulama verisindeki ROC-AUC'ye** göre "
    "yaptık ve en yüksek o çıktı. Test verisinde de sıralama değişmedi. Lojistik regresyonu belirgin şekilde geçiyor. "
    "Random forest'la farkı çok küçük. Gradient boosting'in dosyası daha küçük ve tahmini daha hızlı olduğu için "
    "canlı uygulamada onu kullandık.")

# 2. Karar esigi
st.header("2. Karar eşiği: neden 0,50 değil 0,28?")
sol, sag = st.columns([3, 2], gap="large")
with sol:
    st.markdown(
        f"Model her rezervasyon için bir olasılık verir. 0,50 eşiğinde iptallerin yalnızca **{yuzde(ilk_esik['duyarlilik'])}** "
        f"kadarı yakalanıyordu. Doğrulama verisinde F1'i en yüksek yapan **0,28** eşiğini seçtik: iptallerin "
        f"**{yuzde(secilen['duyarlilik'])}** kadarı yakalanıyor, karşılığında yanlış alarm artıyor. Otel için "
        "hatırlatma mesajı göndermek ucuz olduğu için bu takas mantıklı.")
    esikler = pd.DataFrame([ilk_esik, secilen])[["esik", "dogruluk", "kesinlik", "duyarlilik", "f1",
                                                  "yakalanan_iptal", "kacan_iptal", "yanlis_alarm"]]
    st.dataframe(esikler, hide_index=True, width="stretch", column_config={
        "esik": st.column_config.NumberColumn("Eşik", format="%.2f"), **METRIKLER,
        "yakalanan_iptal": "Yakalanan iptal", "kacan_iptal": "Kaçan iptal", "yanlis_alarm": "Yanlış alarm"})
with sag:
    st.image(str(MODEL_KLASORU / "karmasiklik_matrisi.png"),
             caption="Karmaşıklık matrisi: test verisi, eşik 0,28")

# 3. Testler
st.header("3. Modeli hangi testlerden geçirdik?")
st.markdown("Tek bir test sonucu şanslı bir bölmeye bağlı olabilir. Bu yüzden modeli farklı açılardan sınadık.")

testler = [
    ("Ayrı test verisi", "Verinin %20'si eğitimde hiç kullanılmadı, en sonda bir kez ölçüldü.",
     f"ROC-AUC {ondalik(secilen['roc_auc'])}"),
    ("5 katlı çapraz doğrulama", "Eğitim verisi 5 parçaya bölündü, her seferinde biri sınav oldu.",
     "ROC-AUC {} ± {}".format(*[ondalik(v) for v in capraz.set_index("model").loc["Gradient boosting (ayarli)",
                                                                                ["roc_auc_ortalama", "roc_auc_sapma"]]])),
    ("Zaman testi", "Nisan 2017 öncesiyle eğitildi, sonrası tahmin edildi. Gerçek kullanıma en yakın test.",
     f"ROC-AUC {ondalik(zaman['roc_auc'])}"),
    ("Eşik testi", "0,10 ile 0,90 arasındaki her eşik doğrulama verisinde denendi.", "En iyi F1: 0,28"),
    ("Kalibrasyon", "Model \"%30\" dediğinde gerçekten yaklaşık %30'u iptal oluyor mu?",
     f"En büyük fark {kalibrasyon_farki:.0f} puan"),
]
if ek["referanslar"] is not None:
    r = ek["referanslar"].set_index("yontem")["roc_auc"]
    testler.insert(1, ("Basit kurallarla karşılaştırma", "Tek bir bilgiye bakan kurallar modelle yarıştırıldı.",
                       f"En iyi kural {ondalik(r.iloc[1:3].max())}, model {ondalik(r.iloc[-1])}"))
if ek["guven_araligi"] is not None:
    g = ek["guven_araligi"].set_index("metrik").loc["ROC-AUC"]
    testler.insert(2, ("Güven aralığı", "Test verisi 1.000 kez yeniden örneklendi.",
                       f"%95 aralık {ondalik(g['alt_sinir'])}–{ondalik(g['ust_sinir'])}"))
if ek["model_farki"] is not None:
    testler.insert(3, ("Model farkı testi", "Seçilen modelin farkı aynı örneklerde diğer modellerle ölçüldü.",
                       "LR ve varsayılan GB'den iyi, RF ile benzer"))
if ek["tohum_testi"] is not None:
    t = ek["tohum_testi"]["roc_auc"]
    testler.insert(4, ("Farklı bölme testi", "Veri 5 farklı rastgele şekilde bölünüp model yeniden eğitildi.",
                       f"ROC-AUC {ondalik(t.min())}–{ondalik(t.max())}"))
if ek["segment_testi"] is not None:
    s = ek["segment_testi"]
    testler.append(("Segment testi", "Model otel, segment, müşteri tipi, süre ve mevsim gruplarında ayrı ayrı ölçüldü.",
                    f"{len(s)} grubun hepsinde ROC-AUC ≥ {ondalik(s['roc_auc'].min(), 2)}"))
st.dataframe(pd.DataFrame(testler, columns=["Test", "Ne yaptık?", "Sonuç"]), hide_index=True, width="stretch")

if ek["referanslar"] is not None:
    st.subheader("Model, basit kuralları ne kadar geçiyor?")
    r = ek["referanslar"].copy()
    r["yontem"] = r["yontem"].replace({**MODEL_ADI, "Hep \"iptal olmaz\" (referans)": MODEL_ADI["Referans (hep iptal degil)"],
                                       "Sadece kac gun onceden yapildigina bak": "Kural: sadece kaç gün önceden",
                                       "Sadece pazar segmentine bak": "Kural: sadece pazar segmenti"})
    st.altair_chart(cubuk(r, "roc_auc", "yontem", "Test verisinde ROC-AUC"), width="stretch")
    st.caption("En iyi tek kural bile 0,64'te kalıyor. Model birçok bilgiyi birlikte kullandığı için çok daha iyi ayırıyor.")

if ek["segment_testi"] is not None:
    st.subheader("Model her müşteri grubunda çalışıyor mu?")
    s = ek["segment_testi"].copy()
    s["boyut"] = s["boyut"].map(BOYUT_ADI)
    s["grup"] = s["grup"].map(lambda g: GRUP_ADI.get(g, g))
    boyut = st.segmented_control("Grup türü", list(dict.fromkeys(s["boyut"])), default="Pazar segmenti",
                                 key="segment_boyut") or "Pazar segmenti"
    parca = s[s["boyut"] == boyut]
    parca = parca.assign(iptal_orani=parca["iptal_orani"].map(lambda o: yuzde(o, 1)))
    sol, sag = st.columns(2, gap="large")
    with sol:
        st.altair_chart(cubuk(parca, "roc_auc", "grup", "ROC-AUC", MAVI, 40 * len(parca) + 30), width="stretch")
    with sag:
        st.dataframe(parca[["grup", "rezervasyon", "iptal_orani", "duyarlilik", "kesinlik"]], hide_index=True,
                     width="stretch", column_config={
                         "grup": "Grup", "rezervasyon": "Rezervasyon",
                         "iptal_orani": "İptal oranı",
                         "duyarlilik": METRIKLER["duyarlilik"], "kesinlik": METRIKLER["kesinlik"]})
    st.caption("Model her grupta rastgele tahminden (0,5) belirgin şekilde iyi. Son dakika ve kurumsal rezervasyonlarda "
               "iptal az olduğu için yakalanan iptal oranı daha düşük. 300'den az rezervasyonu olan gruplar gösterilmedi.")

if ek["tohum_testi"] is not None or ek["guven_araligi"] is not None:
    sol, sag = st.columns(2, gap="large")
    if ek["guven_araligi"] is not None:
        with sol:
            st.subheader("Sonuç şansa bağlı mı?")
            guven = ek["guven_araligi"].replace({"metrik": {"Duyarlilik": "Duyarlılık"}})
            st.dataframe(guven, hide_index=True, width="stretch", column_config={
                "metrik": "Metrik", "test_sonucu": st.column_config.NumberColumn("Test sonucu", format="%.3f"),
                "alt_sinir": st.column_config.NumberColumn("%95 alt sınır", format="%.3f"),
                "ust_sinir": st.column_config.NumberColumn("%95 üst sınır", format="%.3f")})
            st.caption("Aralıklar dar: test verisi biraz farklı olsaydı da sonuç neredeyse aynı çıkardı.")
    if ek["tohum_testi"] is not None:
        with sag:
            st.subheader("Veri farklı bölünse?")
            st.dataframe(ek["tohum_testi"][["tohum", "roc_auc", "f1", "duyarlilik"]], hide_index=True, width="stretch",
                         column_config={"tohum": "Rastgele bölme no", **METRIKLER})
            st.caption("Beş farklı bölmede de sonuç birbirine çok yakın.")

st.subheader("Zaman testi: gerçek kullanımda ne beklemeli?")
st.markdown(
    f"Model geçmişle eğitilip geleceği tahmin ettiğinde ROC-AUC **{ondalik(zaman['roc_auc'])}**'e, yakalanan iptal "
    f"oranı **{yuzde(zaman['duyarlilik'])}**'e düşüyor. Çünkü iptal oranı yıllar içinde arttı (%20'den %32'ye). "
    "Gerçek kullanımda bu değerlere yakın bir başarı beklenmeli ve model düzenli olarak yeni veriyle yeniden eğitilmeli.")

# 4. Degisken onemi
st.header("4. Model en çok neye bakıyor?")
onem = oku("degisken_onemi.csv").head(8)
onem["degisken"] = onem["degisken"].map(TURKCE)
sol, sag = st.columns([3, 2], gap="large")
with sol:
    st.altair_chart(cubuk(onem, "roc_auc_dususu", "degisken", "Bilgi karıştırılınca ROC-AUC'deki düşüş"), width="stretch")
with sag:
    st.markdown(
        "Bir bilginin değerlerini rastgele karıştırıp modelin başarısının ne kadar düştüğüne baktık. En çok düşüren "
        "bilgi en önemlisi.\n\n"
        "Rezervasyon **ne kadar erken** yapıldıysa iptal riski o kadar artıyor. **Online acente** ve **grup** "
        "rezervasyonları daha riskli, **özel istekte** bulunan misafirler daha az iptal ediyor.\n\n"
        "Bu sonuçlar bir **ilişki** gösterir, iptalin nedenini kanıtlamaz.")

sol, sag = st.columns(2)
sol.link_button("Model kartını oku (amaç, veri, sınırlılıklar, etik)", f"{REPO}/blob/main/model/MODEL_KARTI.md",
                 width="stretch")
sag.link_button("Modeli Hugging Face'te gör ve indir", HUGGING_FACE, width="stretch")
gecis_butonlari("tahmin", "dashboard", "ana")
