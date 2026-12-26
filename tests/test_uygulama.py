"""Canli uygulamanin testleri: sayfalar aciliyor mu, form dogru calisiyor mu?

Streamlit'in kendi test araci (AppTest) uygulamayi tarayici olmadan calistirir.
Calistirma (repo ana klasorunden):  python -m pytest tests -v
"""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

UYGULAMA = str(Path(__file__).resolve().parents[1] / "app" / "app.py")
HESAPLA = "FormSubmitter:rezervasyon-İptal riskini hesapla"


def ac(sayfa=None):
    uygulama = AppTest.from_file(UYGULAMA, default_timeout=120).run()
    if sayfa:
        uygulama.switch_page(sayfa).run()
    return uygulama


@pytest.mark.parametrize("sayfa", [None, "sayfalar/tahmin.py", "sayfalar/model_sonuclari.py",
                                   "sayfalar/dashboard.py"])
def test_sayfa_hatasiz_aciliyor(sayfa):
    uygulama = ac(sayfa)
    assert not uygulama.exception


def test_sonuc_hesapla_butonundan_once_gorunmuyor():
    uygulama = ac("sayfalar/tahmin.py")
    assert not any(m.label == "İptal olasılığı" for m in uygulama.metric)


def test_hesapla_butonu_sonuc_gosteriyor():
    uygulama = ac("sayfalar/tahmin.py")
    uygulama.button(key=HESAPLA).click().run()
    sonuc = [m.value for m in uygulama.metric if m.label == "İptal olasılığı"]
    assert sonuc and sonuc[0].startswith("%")


def test_hazir_ornek_formu_dolduruyor():
    uygulama = ac("sayfalar/tahmin.py")
    uygulama.button[1].click().run()
    assert uygulama.number_input(key="lead_time").value != 49


def test_misafir_yoksa_uyari():
    uygulama = ac("sayfalar/tahmin.py")
    uygulama.number_input(key="adults").set_value(0)
    uygulama.button(key=HESAPLA).click().run()
    assert any("misafir" in w.value for w in uygulama.warning)


def test_sehir_otelinde_h_odasi_icin_uyari():
    uygulama = ac("sayfalar/tahmin.py")
    uygulama.selectbox(key="reserved_room_type").set_value("H")
    uygulama.button(key=HESAPLA).click().run()
    assert any("H tipi" in w.value for w in uygulama.warning)


def test_model_sayfasi_tum_metrikleri_gosteriyor():
    uygulama = ac("sayfalar/model_sonuclari.py")
    tablo = uygulama.dataframe[0].value
    for sutun in ["dogruluk", "kesinlik", "duyarlilik", "f1", "roc_auc", "gini"]:
        assert sutun in tablo.columns
    assert len(tablo) == 5


def test_model_sayfasinda_on_test_listeleniyor():
    uygulama = ac("sayfalar/model_sonuclari.py")
    testler = [d.value for d in uygulama.dataframe if "Test" in d.value.columns][0]
    assert len(testler) == 10
