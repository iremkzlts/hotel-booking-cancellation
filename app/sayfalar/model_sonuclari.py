"""Model sonuclari sayfasi: model/ klasorundeki degerlendirme dosyalarini gosterir."""
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

MODEL_KLASORU = Path(__file__).resolve().parents[2] / "model"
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


def oku(dosya):
    return pd.read_csv(MODEL_KLASORU / dosya)


def binlik(sayi):
    return f"{sayi:,.0f}".replace(",", ".")


degerlendirme = oku("degerlendirme.csv")
test = degerlendirme[degerlendirme["grup"] == "Tum test"].iloc[-1]  # secilen esikteki satir
zaman = degerlendirme[degerlendirme["grup"] == "Zaman testi"].iloc[0]
iptaller = test["yakalanan_iptal"] + test["kacan_iptal"]

st.title("Modele ne kadar güvenebiliriz?")
st.write(f"Modelin hiç görmediği {binlik(iptaller + test['yanlis_alarm'] + test['dogru_kalan'])} "
         "rezervasyonda denedik.")
a, b, c = st.columns(3)
a.metric("Yakalanan iptal", f"{binlik(test['yakalanan_iptal'])} / {binlik(iptaller)}")
b.metric("Kaçan iptal", binlik(test["kacan_iptal"]))
c.metric("Yanlış alarm", binlik(test["yanlis_alarm"]))
st.write(f"İptallerin %{test['duyarlilik'] * 100:.0f} kadarını yakalıyor. Uyarı verdiği rezervasyonların "
         f"%{test['kesinlik'] * 100:.0f} kadarı gerçekten iptal oluyor. Geçmişle eğitip sonraki ayları tahmin "
         f"ettiğimizde ise iptallerin %{zaman['duyarlilik'] * 100:.0f} kadarını yakalıyor. Gerçek kullanımda "
         "buna yakın bir sonuç bekleyin.")

sol, sag = st.columns(2, gap="large")
with sol:
    st.subheader("Tahminde en etkili bilgiler")
    onem = oku("degisken_onemi.csv").head(8)
    onem["degisken"] = onem["degisken"].map(TURKCE)
    st.altair_chart(alt.Chart(onem).mark_bar(color="#FFC65C", cornerRadiusEnd=4, height=18).encode(
        x=alt.X("roc_auc_dususu", title="Bilgi karıştırılınca ROC-AUC'deki düşüş", axis=alt.Axis(grid=False)),
        y=alt.Y("degisken", sort=None, title=None, axis=alt.Axis(labelLimit=220)),
        tooltip=[alt.Tooltip("degisken", title="Bilgi"), alt.Tooltip("roc_auc_dususu", title="Düşüş")],
    ).properties(height=300, description="En etkili bilgiler: " + ", ".join(onem["degisken"])), width="stretch")
    with st.expander("Grafiği tablo olarak göster"):
        st.table(onem.set_index("degisken").rename(columns={"roc_auc_dususu": "ROC-AUC düşüşü"}).rename_axis("Bilgi"))
with sag:
    st.subheader("Denenen modeller")
    modeller = oku("sonuclar.csv").query("kume == 'test'")[["model", "roc_auc", "dogruluk"]]
    modeller["model"] = modeller["model"].replace({
        "Referans (hep iptal degil)": "Referans (hep \"iptal olmaz\")",
        "Gradient boosting (ayarli)": "Gradient boosting, ayarlı (seçilen)"})
    st.dataframe(modeller.sort_values("roc_auc", ascending=False), hide_index=True, width="stretch", column_config={
        "model": "Model", "roc_auc": st.column_config.NumberColumn("ROC-AUC", format="%.3f"),
        "dogruluk": st.column_config.NumberColumn("Doğruluk (eşik 0,50)", format="%.3f")})
    st.caption("ROC-AUC: 0,5 rastgele tahmin, 1 kusursuz ayırma.")
st.link_button("Model kartını oku",
               "https://github.com/iremkzlts/hotel-booking-cancellation/blob/main/model/MODEL_KARTI.md")
