"""Tahmin sayfasi: once rezervasyon bilgileri secilir, "Hesapla" denince sonuc gosterilir.

Modeli yeniden egitmez. model/kayitli_model/ klasorundeki hazir modeli ve karar esigini okur.
"""
import json
import joblib
import pandas as pd
import streamlit as st

from gorsel import otel_ciz
from ortak import KAYITLI_MODEL, gecis_butonlari

ORTALAMA_IPTAL = 27  # verideki 100 rezervasyondan kaci iptal (mart_model_features)

# Ekranda gorunen Turkce ad -> modelin bildigi deger
AY = {ad: i + 1 for i, ad in enumerate([
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
    "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"])}
OTEL = {"Şehir oteli (Lizbon)": "City Hotel", "Tatil oteli (Algarve)": "Resort Hotel"}
YEMEK = {"Oda + kahvaltı": "BB", "Yarım pansiyon": "HB", "Tam pansiyon": "FB", "Yemeksiz": "SC"}
SEGMENT = {
    "Online acente": "Online TA", "Acente / tur operatörü": "Offline TA/TO",
    "Doğrudan otelden": "Direct", "Grup": "Groups", "Kurumsal": "Corporate",
    "Ücretsiz konaklama": "Complementary", "Havayolu": "Aviation",
}
KANAL = {
    "Acente / tur operatörü": "TA/TO", "Doğrudan": "Direct", "Kurumsal": "Corporate",
    "Global dağıtım sistemi (GDS)": "GDS",
}
MUSTERI = {
    "Bireysel": "Transient", "Bireysel, başka rezervasyonla bağlantılı": "Transient-Party",
    "Sözleşmeli": "Contract", "Grup": "Group",
}
DEPOZITO = {"Depozito yok": "No Deposit", "İade edilmez": "Non Refund", "İade edilir": "Refundable"}
CEVIRI = {
    "hotel": OTEL, "arrival_month": AY, "meal": YEMEK, "market_segment": SEGMENT,
    "distribution_channel": KANAL, "customer_type": MUSTERI, "deposit_type": DEPOZITO,
}
# Verideki oda kodlari. H tipi yalnizca tatil otelinde var.
ODALAR = list("ABCDEFGH")

# Verideki tipik rezervasyon: sayilarda ortanca, seceneklerde en sik gorulen deger
TIPIK = {
    "hotel": "Şehir oteli (Lizbon)", "arrival_month": "Temmuz", "lead_time": 49,
    "stays_in_weekend_nights": 1, "stays_in_week_nights": 2, "adults": 2, "children": 0,
    "babies": 0, "is_repeated_guest": False, "previous_cancellations": 0,
    "previous_bookings_not_canceled": 0, "meal": "Oda + kahvaltı",
    "market_segment": "Online acente", "distribution_channel": "Acente / tur operatörü",
    "customer_type": "Bireysel", "deposit_type": "Depozito yok", "reserved_room_type": "A",
    "total_of_special_requests": 0, "adr": 98.0,
}
ORNEKLER = {
    "Tipik rezervasyon": {},
    "Aylar öncesinden tatil": {"hotel": "Tatil oteli (Algarve)", "arrival_month": "Ağustos",
                               "lead_time": 240, "stays_in_week_nights": 5,
                               "stays_in_weekend_nights": 2, "adr": 160.0},
    "Son dakika, doğrudan otelden": {"lead_time": 2, "market_segment": "Doğrudan otelden",
                                     "distribution_channel": "Doğrudan", "stays_in_week_nights": 1,
                                     "total_of_special_requests": 1},
    "Sık gelen iş misafiri": {"lead_time": 7, "market_segment": "Kurumsal",
                              "distribution_channel": "Kurumsal", "adults": 1,
                              "is_repeated_guest": True, "previous_bookings_not_canceled": 5,
                              "stays_in_weekend_nights": 0, "adr": 70.0},
}
ETIKET = {
    "hotel": "Otel", "arrival_month": "Varış ayı", "lead_time": "Kaç gün önceden yapıldı?",
    "stays_in_weekend_nights": "Hafta sonu gece", "stays_in_week_nights": "Hafta içi gece",
    "adults": "Yetişkin", "children": "Çocuk", "babies": "Bebek",
    "is_repeated_guest": "Daha önce bu otelde kaldı", "previous_cancellations": "Önceki iptal sayısı",
    "previous_bookings_not_canceled": "İptal etmediği önceki rezervasyon", "meal": "Yemek",
    "market_segment": "Pazar segmenti", "distribution_channel": "Dağıtım kanalı",
    "customer_type": "Müşteri tipi", "deposit_type": "Depozito",
    "reserved_room_type": "Oda tipi (veri setindeki kod)",
    "total_of_special_requests": "Özel istek sayısı", "adr": "Günlük fiyat (€)",
}

# Her alanin yaninda (?) isaretinde gorunen aciklama
YARDIM = {
    "hotel": "Lizbon'daki şehir oteli mi, Algarve'deki tatil oteli mi?",
    "lead_time": "Rezervasyon, varış gününden kaç gün önce yapıldı? Modelin en çok baktığı bilgi.",
    "market_segment": "Rezervasyon hangi yoldan geldi? Grup ve online acente rezervasyonları daha sık iptal ediliyor.",
    "total_of_special_requests": "Misafirin istediği ek şeyler (yüksek kat, bebek yatağı gibi). İstek yapanlar daha az iptal ediyor.",
    "adr": "Bir gecenin ortalama fiyatı (euro).",
    "reserved_room_type": "Veri setinde oda tipleri harflerle kodlanmış. H tipi yalnızca tatil otelinde var.",
    "deposit_type": "Rezervasyon sırasında depozito alındı mı?",
    "customer_type": "Bireysel, grup veya sözleşmeli (şirket anlaşmalı) misafir.",
    "distribution_channel": "Rezervasyonun otele ulaştığı kanal.",
    "previous_cancellations": "Bu misafirin daha önce iptal ettiği rezervasyon sayısı.",
    "previous_bookings_not_canceled": "Bu misafirin daha önce iptal etmeden tamamladığı rezervasyon sayısı.",
}


@st.cache_resource
def modeli_yukle():
    """Model bir kez okunur, sonraki tahminlerde bellekten kullanilir."""
    model = joblib.load(KAYITLI_MODEL / "iptal_modeli.joblib")
    esik = json.loads((KAYITLI_MODEL / "esik.json").read_text(encoding="utf-8"))["esik"]
    return model, esik


def modele_cevir(secimler):
    """Ekrandaki Turkce secimleri modelin bekledigi degerlere cevirir."""
    satir = {ad: CEVIRI[ad][d] if ad in CEVIRI else d for ad, d in secimler.items()}
    satir["is_repeated_guest"] = int(satir["is_repeated_guest"])
    return satir


def ornek_sec(ad):
    """Hazir ornegin degerlerini forma yazar, eski sonucu temizler."""
    st.session_state.update(TIPIK | ORNEKLER[ad])
    st.session_state.pop("sonuc", None)


def sayi(alan, ad, en_az, en_cok, **ek):
    alan.number_input(ETIKET[ad], en_az, en_cok, key=ad, help=YARDIM.get(ad), **ek)


def secim(alan, ad, secenekler=None):
    alan.selectbox(ETIKET[ad], secenekler or list(CEVIRI[ad]), key=ad, help=YARDIM.get(ad))


def formu_ciz():
    """Butun bilgiler tek formda. Form, Hesapla butonuna basilana kadar tahmin yapmaz."""
    with st.form("rezervasyon"):
        st.markdown("**Rezervasyon**")
        a, b, c = st.columns(3)
        secim(a, "hotel")
        secim(b, "arrival_month")
        sayi(c, "lead_time", 0, 730)
        secim(a, "market_segment")
        secim(b, "distribution_channel")
        secim(c, "deposit_type")

        st.markdown("**Konaklama**")
        a, b, c = st.columns(3)
        sayi(a, "stays_in_week_nights", 0, 50)
        sayi(b, "stays_in_weekend_nights", 0, 20)
        sayi(c, "adr", 0.0, 510.0, step=5.0)
        secim(a, "meal")
        secim(b, "reserved_room_type", ODALAR)
        sayi(c, "total_of_special_requests", 0, 5)

        st.markdown("**Misafir**")
        a, b, c = st.columns(3)
        sayi(a, "adults", 0, 10)
        sayi(b, "children", 0, 10)
        sayi(c, "babies", 0, 10)
        secim(a, "customer_type")
        sayi(b, "previous_cancellations", 0, 26)
        sayi(c, "previous_bookings_not_canceled", 0, 72)
        st.checkbox(ETIKET["is_repeated_guest"], key="is_repeated_guest")

        return st.form_submit_button("İptal riskini hesapla", type="primary", width="stretch")


def hata_bul(secimler):
    if secimler["adults"] + secimler["children"] + secimler["babies"] == 0:
        return "Tahmin için en az bir misafir girin."
    if secimler["stays_in_week_nights"] + secimler["stays_in_weekend_nights"] == 0:
        return "Tahmin için en az bir gece girin."
    if secimler["hotel"].startswith("Şehir") and secimler["reserved_room_type"] == "H":
        return "H tipi oda yalnızca tatil otelinde var. Başka bir oda tipi seçin."
    return None


def etkileri_bul(model, secimler, olasilik):
    """Her bilgiyi tek tek tipik degerine cevirip tahminin kac puan degistigini olcer."""
    degisenler = [ad for ad in TIPIK if secimler[ad] != TIPIK[ad]]
    if not degisenler:
        return []
    denemeler = pd.DataFrame([modele_cevir(secimler | {ad: TIPIK[ad]}) for ad in degisenler])
    farklar = olasilik - model.predict_proba(denemeler)[:, 1]
    etkiler = sorted(zip(degisenler, farklar * 100), key=lambda e: -abs(e[1]))
    return [(ad, fark) for ad, fark in etkiler if abs(fark) >= 1][:3]


def sonucu_yaz(model, esik, secimler, olasilik):
    st.subheader("Sonuç")
    cizim, metin = st.columns([3, 2], gap="large")
    with cizim:
        st.markdown(otel_ciz(olasilik, OTEL[secimler["hotel"]]), unsafe_allow_html=True)
        st.caption("Her pencere bu rezervasyona benzeyen bir rezervasyon. Işığı sönen pencereler, "
                   "modelin iptal beklediği rezervasyonlar.")
    with metin:
        riskli = olasilik >= esik
        st.metric("İptal olasılığı", f"%{olasilik * 100:.0f}",
                  f"Ortalama: %{ORTALAMA_IPTAL}", delta_color="off", delta_arrow="off")
        if riskli:
            st.markdown(":orange[**İptal riski var.**] Misafire hatırlatma mesajı gönderin veya teyit isteyin.")
        else:
            st.markdown(":green[**İptal riski düşük.**] Ek bir işlem gerekmiyor.")
        st.caption(f"Model, olasılık %{esik * 100:.0f} ve üstündeyse uyarı verir. Bu eşik, iptallerin "
                   "çoğunu yakalamak için seçildi.")

        st.markdown("**Bu tahmini en çok ne değiştiriyor?**")
        satirlar = []
        for ad, fark in etkileri_bul(model, secimler, olasilik):
            deger = secimler[ad]
            if isinstance(deger, bool):
                deger = "evet" if deger else "hayır"
            elif isinstance(deger, float):
                deger = f"{deger:.0f} €"
            renk = "orange" if fark > 0 else "green"
            satirlar.append(f":{renk}[**{fark:+.0f} puan**] {ETIKET[ad].split(' (')[0].rstrip('?')}: {deger}")
        if satirlar:
            st.markdown("  \n".join(satirlar))
            st.caption("Tipik bir rezervasyona göre fark. İlişki gösterir, iptalin nedeni olduğunu kanıtlamaz.")
        else:
            st.markdown("Bilgiler tipik bir rezervasyona çok yakın. Bir değeri değiştirip etkisini görün.")
    st.info("Bu bir tahmindir. Rezervasyon yalnızca buna bakılarak reddedilmemeli veya farklı fiyatlandırılmamalıdır.")


for ad, deger in TIPIK.items():
    st.session_state.setdefault(ad, deger)
model, esik = modeli_yukle()

st.title("Bu rezervasyon iptal edilir mi?")
st.markdown("**1.** Rezervasyon bilgilerini seçin veya hazır bir örnekle başlayın. "
            "**2.** *İptal riskini hesapla* butonuna basın. **3.** Sonuç formun altında görünür.")
st.caption("Hazır örnekler")
for sutun, ad in zip(st.columns(len(ORNEKLER)), ORNEKLER):
    sutun.button(ad, on_click=ornek_sec, args=(ad,), width="stretch")

if formu_ciz():
    secimler = {ad: st.session_state[ad] for ad in TIPIK}
    hata = hata_bul(secimler)
    if hata:
        st.session_state.pop("sonuc", None)
        st.warning(hata)
    else:
        olasilik = float(model.predict_proba(pd.DataFrame([modele_cevir(secimler)]))[0, 1])
        st.session_state["sonuc"] = (secimler, olasilik)

if "sonuc" in st.session_state:
    sonucu_yaz(model, esik, *st.session_state["sonuc"])
else:
    st.caption("Sonuç burada görünecek.")

gecis_butonlari("model", "dashboard", "ana")
