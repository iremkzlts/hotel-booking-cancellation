"""Dashboard sayfasi: Looker Studio raporunu uygulamanin icinde gosterir."""
import streamlit as st

from ortak import gecis_butonlari

RAPOR = "reporting/55dc2678-148c-459a-8ec7-e3a4e050e54b"

st.title("Geçmiş rezervasyonlar ne söylüyor?")
st.write("119.208 rezervasyonun iptal oranları, hava durumu ve havalimanı gecikmeleriyle birlikte. "
         "Sayfalar arasında raporun kendi menüsünden geçin.")
st.caption("Rapor bütün kayıtları gösterir, iptal oranı %37,1. Tahmin modeli ise tekrarlanan kayıtlar "
           "çıkarılarak eğitildi, o veride oran %27,3. Raporda kopya satırı filtresiyle aynı oranı görebilirsiniz.")
st.link_button("Raporu Looker Studio'da aç", f"https://datastudio.google.com/{RAPOR}")
st.iframe(f"https://datastudio.google.com/embed/{RAPOR}", height=820)
gecis_butonlari("tahmin", "model", "ana")
