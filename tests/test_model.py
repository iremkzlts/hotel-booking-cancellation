"""Kayitli modelin ve sonuc dosyalarinin testleri.

Calistirma (repo ana klasorunden):  python -m pytest tests -v
"""
import json
from pathlib import Path

import joblib
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score

from train import GIRDILER, veriyi_oku

MODEL = Path(__file__).resolve().parents[1] / "model"
KAYIT = MODEL / "kayitli_model"


@pytest.fixture(scope="module")
def model():
    return joblib.load(KAYIT / "iptal_modeli.joblib")


@pytest.fixture(scope="module")
def ayarlar():
    return json.loads((KAYIT / "ayarlar.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def ornek(ayarlar):
    return ayarlar["ornek_girdi"]


def olasilik(model, girdi):
    return float(model.predict_proba(pd.DataFrame([girdi]))[0, 1])


# Kayitli dosyalar

def test_model_yukleniyor_ve_tahmin_veriyor(model, ornek):
    assert 0 <= olasilik(model, ornek) <= 1


def test_esik_dosyasi_ayarlarla_ayni(ayarlar):
    esik = json.loads((KAYIT / "esik.json").read_text(encoding="utf-8"))["esik"]
    assert esik == ayarlar["karar_esigi"]
    assert 0 < esik < 1


def test_ayarlar_dosyasi_egitimdeki_girdilerle_ayni(ayarlar):
    girdiler = list(ayarlar["girdiler"]["sayisal"]) + list(ayarlar["girdiler"]["kategorik"])
    assert girdiler == GIRDILER


def test_ornek_girdi_eksiksiz(ornek):
    assert set(ornek) == set(GIRDILER)


# Tahminlerin dogrulugu

def test_toplu_tahminler_0_ile_1_arasinda(model):
    veri = veriyi_oku().sample(1000, random_state=0)
    sonuc = model.predict_proba(veri[GIRDILER])[:, 1]
    assert len(sonuc) == 1000
    assert ((sonuc >= 0) & (sonuc <= 1)).all()


def test_ayni_girdi_hep_ayni_sonucu_veriyor(model, ornek):
    assert olasilik(model, ornek) == olasilik(model, ornek)


def test_bilinmeyen_kategori_hata_vermiyor(model, ornek):
    # Egitimde gorulmeyen bir deger gelirse model hata vermemeli
    assert 0 <= olasilik(model, ornek | {"meal": "Bilinmeyen paket", "reserved_room_type": "Z"}) <= 1


def test_eksik_sutunda_anlasilir_hata(model, ornek):
    eksik = {k: v for k, v in ornek.items() if k != "lead_time"}
    with pytest.raises(ValueError):
        model.predict_proba(pd.DataFrame([eksik]))


# Mantik testleri: model veride gorulen bilinen iliskileri yakaliyor mu?

def test_erken_rezervasyon_daha_riskli(model, ornek):
    assert olasilik(model, ornek | {"lead_time": 300}) > olasilik(model, ornek | {"lead_time": 3})


def test_onceki_iptaller_riski_artiriyor(model, ornek):
    assert olasilik(model, ornek | {"previous_cancellations": 3}) > olasilik(model, ornek)


def test_ozel_istek_riski_azaltiyor(model, ornek):
    assert olasilik(model, ornek | {"total_of_special_requests": 3}) < olasilik(model, ornek)


# Sonuclar dosyalarla tutarli mi?

def test_test_roc_auc_kayitli_tahminlerden_yeniden_hesaplaniyor():
    tahmin = pd.read_csv(MODEL / "tahminler.csv").query("kume == 'test'")
    sonuclar = pd.read_csv(MODEL / "sonuclar.csv").query("kume == 'test'").set_index("model")
    assert roc_auc_score(tahmin["gercek"], tahmin["olasilik"]) == pytest.approx(
        sonuclar.loc["Gradient boosting (ayarli)", "roc_auc"], abs=0.002)


def test_secilen_model_referansi_ve_lojistik_regresyonu_geciyor():
    test = pd.read_csv(MODEL / "sonuclar.csv").query("kume == 'test'").set_index("model")["roc_auc"]
    assert test["Gradient boosting (ayarli)"] > test["Referans (hep iptal degil)"] + 0.25
    assert test["Gradient boosting (ayarli)"] > test["Lojistik regresyon"] + 0.03


def test_secilen_model_dogrulamada_en_iyi():
    dogrulama = pd.read_csv(MODEL / "sonuclar.csv").query("kume == 'dogrulama'").set_index("model")["roc_auc"]
    assert dogrulama.idxmax() == "Gradient boosting (ayarli)"


def test_esik_dogrulamada_en_yuksek_f1_veren_esik(ayarlar):
    tablo = pd.read_csv(MODEL / "esik_tablosu.csv")
    assert tablo.loc[tablo["f1"].idxmax(), "esik"] == pytest.approx(ayarlar["karar_esigi"])


def test_capraz_dogrulama_sonucu_kararli():
    capraz = pd.read_csv(MODEL / "capraz_dogrulama.csv").set_index("model")
    assert capraz.loc["Gradient boosting (ayarli)", "roc_auc_sapma"] < 0.02
