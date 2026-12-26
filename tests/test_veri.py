"""Modelin kullandigi veri tablosunun testleri (dbt ciktisi: mart_model_features).

Calistirma (repo ana klasorunden):  python -m pytest tests -v
"""
import pytest

from train import GIRDILER, HEDEF, veriyi_ayir, veriyi_oku

# Rezervasyon aninda bilinmeyen veya sonucu ele veren sutunlar. Modele girerse veri sizintisi olur.
SIZINTI = ["reservation_status", "reservation_status_date", "assigned_room_type", "booking_changes",
           "days_in_waiting_list", "is_canceled", "country", "agent", "company"]


@pytest.fixture(scope="module")
def veri():
    return veriyi_oku()


def test_satir_sayisi_beklenen_gibi(veri):
    # Tekrarlanan 32.238 satir cikarilinca 86.970 rezervasyon kalmali
    assert len(veri) == 86_970


def test_rezervasyon_numaralari_tekrarlanmiyor(veri):
    assert veri["booking_id"].is_unique


def test_hedef_sadece_0_ve_1(veri):
    assert set(veri[HEDEF].unique()) == {0, 1}


def test_iptal_orani_beklenen_aralikta(veri):
    # Tekrarlar cikarilinca iptal orani %27,3
    assert veri[HEDEF].mean() == pytest.approx(0.273, abs=0.002)


def test_girdilerde_bos_deger_yok(veri):
    assert veri[GIRDILER].isna().sum().sum() == 0


def test_girdilerde_veri_sizintisi_yok():
    assert not set(SIZINTI) & set(GIRDILER)


def test_girdi_sayisi_19():
    assert len(GIRDILER) == 19


@pytest.mark.parametrize("sutun,en_az,en_cok", [
    ("lead_time", 0, 737), ("adults", 0, 55), ("arrival_month", 1, 12), ("adr", 0, 510)])
def test_sayilar_mantikli_aralikta(veri, sutun, en_az, en_cok):
    assert veri[sutun].between(en_az, en_cok).all()


def test_bolme_60_20_20_ve_iptal_orani_korunuyor(veri):
    egitim, dogrulama, test = veriyi_ayir(veri)
    assert len(egitim) + len(dogrulama) + len(test) == len(veri)
    assert len(egitim) / len(veri) == pytest.approx(0.6, abs=0.001)
    assert len(test) / len(veri) == pytest.approx(0.2, abs=0.001)
    for parca in (egitim, dogrulama, test):
        assert parca[HEDEF].mean() == pytest.approx(veri[HEDEF].mean(), abs=0.002)


def test_bolmede_ayni_rezervasyon_iki_yerde_yok(veri):
    egitim, dogrulama, test = veriyi_ayir(veri)
    kimlikler = [set(p["booking_id"]) for p in (egitim, dogrulama, test)]
    assert not (kimlikler[0] & kimlikler[1] or kimlikler[0] & kimlikler[2] or kimlikler[1] & kimlikler[2])
