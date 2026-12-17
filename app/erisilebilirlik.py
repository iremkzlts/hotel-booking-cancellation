"""Erisilebilirlik menusu: yazi boyutu, yuksek karsitlik, sade yazi tipi ve hareketi azaltma."""
import streamlit as st

YAZI_BOYUTU = {"Normal": 100, "Büyük": 125, "Çok büyük": 150}

# Dar ekranda ve yuksek yakinlastirmada sutunlar ezilmek yerine alt alta gecer.
DUZEN = """
[data-testid="stHorizontalBlock"] {flex-wrap: wrap;}
[data-testid="stColumn"] {min-width: min(100%, 10.5rem);}
[data-testid="stColumn"]:has(.otel), [data-testid="stColumn"]:has([data-testid="stTabs"]) {min-width: min(100%, 21rem);}
[data-testid="stColumn"]:has(h3), [data-testid="stColumn"]:has(table) {min-width: min(100%, 17rem);}
h1, h2, h3, p, label {overflow-wrap: anywhere;}
:is(a, button, input, [role="tab"], [role="combobox"]):focus-visible {outline: 3px solid #FFC65C !important; outline-offset: 2px;}
.st-key-erisilebilirlik {position: fixed; top: .55rem; right: 3.2rem; z-index: 999991; width: auto;}
"""
KARSITLIK = """
.stApp, [data-testid="stHeader"], [data-testid="stPopoverBody"], [data-testid="stSidebar"] {background: #000 !important;}
.stApp *, [data-testid="stPopoverBody"] * {border-color: #FFF !important;}
.stApp :is(h1, h2, h3, p, label, span, li, summary, input, td, th, a),
[data-testid="stPopoverBody"] :is(p, label, span) {color: #FFF !important;}
.stApp [data-testid="stMarkdownContainer"] strong span, .stApp span strong {color: #FFD500 !important;}
[data-testid="stCaptionContainer"] {opacity: 1 !important;}
.stApp :is(input, [data-baseweb="select"] > div, [data-testid="stNumberInputContainer"], button) {background: #000 !important;}
"""
SADE_YAZI = ".stApp *:not([data-testid='stIconMaterial']), [data-testid='stPopoverBody'] *:not([data-testid='stIconMaterial']) {font-family: Verdana, Tahoma, sans-serif !important;}"
HAREKETSIZ = "*, *::before, *::after {animation: none !important; transition: none !important;}"


def menuyu_goster():
    """Menuyu cizer ve secimleri butun sayfalara uygular."""
    with st.container(key="erisilebilirlik"):
        with st.popover("Erişilebilirlik"):
            boyut = st.radio("Yazı boyutu", list(YAZI_BOYUTU), key="e_boyut")
            karsitlik = st.toggle("Yüksek karşıtlık", key="e_karsitlik")
            sade = st.toggle("Sade yazı tipi", key="e_yazi")
            hareketsiz = st.toggle("Hareketi azalt", key="e_hareket")
    stil = DUZEN + f"html {{font-size: {YAZI_BOYUTU[boyut]}%;}}"
    stil += KARSITLIK if karsitlik else ""
    stil += SADE_YAZI if sade else ""
    stil += HAREKETSIZ if hareketsiz else ""
    st.html(f"<style>{stil}</style>")
    # Ekran okuyucular metni Turkce seslendirsin
    st.html("<script>document.documentElement.lang = 'tr';</script>", unsafe_allow_javascript=True)
