"""Otel rezervasyon iptali uygulamasi (Bolum 2): sayfalari ve ortak gorunumu kurar.

Calistirma (repo ana klasorunden):
    streamlit run app/app.py
"""
import streamlit as st

from erisilebilirlik import menuyu_goster
from gorsel import STIL

st.set_page_config(page_title="Bu misafir gelecek mi?", page_icon="🏨", layout="wide")
st.html(STIL)
menuyu_goster()

st.navigation([
    st.Page("sayfalar/tahmin.py", title="Tahmin", default=True),
    st.Page("sayfalar/dashboard.py", title="Dashboard"),
    st.Page("sayfalar/model_sonuclari.py", title="Model sonuçları"),
], position="top").run()
