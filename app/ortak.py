"""Sayfalarin ortak kullandigi yollar, sayi bicimleri ve sayfa gecis butonlari."""
from pathlib import Path

import pandas as pd
import streamlit as st

KOK = Path(__file__).resolve().parents[1]
MODEL_KLASORU = KOK / "model"
KAYITLI_MODEL = MODEL_KLASORU / "kayitli_model"
EK_TESTLER = MODEL_KLASORU / "ek_testler"
REPO = "https://github.com/iremkzlts/hotel-booking-cancellation"
HUGGING_FACE = "https://huggingface.co/ElifUyr/otel-iptal-tahmini"

SAYFALAR = {
    "ana": ("sayfalar/ana_sayfa.py", "Proje hakkında"),
    "tahmin": ("sayfalar/tahmin.py", "Tahmini dene"),
    "model": ("sayfalar/model_sonuclari.py", "Model ve testler"),
    "dashboard": ("sayfalar/dashboard.py", "Dashboard"),
}


def oku(dosya, klasor=MODEL_KLASORU):
    """Model klasorundeki bir sonuc dosyasini okur. Dosya yoksa None dondurur."""
    yol = klasor / dosya
    return pd.read_csv(yol) if yol.exists() else None


def binlik(sayi):
    return f"{sayi:,.0f}".replace(",", ".")


def yuzde(oran, basamak=0):
    return f"%{oran * 100:.{basamak}f}".replace(".", ",")


def ondalik(sayi, basamak=3):
    return f"{sayi:.{basamak}f}".replace(".", ",")


def gecis_butonlari(*hedefler):
    """Sayfanin sonunda diger sayfalara giden butonlar."""
    st.divider()
    st.markdown("**Devam edin**")
    for sutun, hedef in zip(st.columns(len(hedefler)), hedefler):
        dosya, ad = SAYFALAR[hedef]
        sutun.page_link(dosya, label=f"{ad} →", width="stretch")
