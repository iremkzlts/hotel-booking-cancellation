"""Otel rezervasyon iptali uygulamasi (Bolum 2): sayfalari ve ortak gorunumu kurar.

Calistirma (repo ana klasorunden):
    streamlit run app/app.py
"""
import streamlit as st

from erisilebilirlik import menuyu_goster
from gorsel import STIL
from ortak import SAYFALAR

st.set_page_config(page_title="Otel rezervasyon iptali tahmini", page_icon="🏨", layout="wide")
st.html(STIL)
menuyu_goster()


# Sayfalar ustte sekme olarak gorunur. Ilk acilan sayfa projeyi anlatir.
st.navigation([st.Page(dosya, title=ad, default=(anahtar == "ana")) for anahtar, (dosya, ad) in SAYFALAR.items()],
              position="top").run()
