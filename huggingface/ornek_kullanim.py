"""Hugging Face'teki modeli indirip bir rezervasyon icin iptal olasiligi hesaplar.

Kurulum:  pip install huggingface_hub scikit-learn==1.10.0 joblib pandas
Calistirma:  python ornek_kullanim.py

Uyari: joblib dosyalari acilirken kod calistirabilir. Yalnizca guvendiginiz kaynaktan indirdiginiz
model dosyalarini acin.
"""
import json

import joblib
import pandas as pd
from huggingface_hub import hf_hub_download

DEPO = "ElifUyr/otel-iptal-tahmini"

model = joblib.load(hf_hub_download(DEPO, "iptal_modeli.joblib"))
with open(hf_hub_download(DEPO, "ayarlar.json"), encoding="utf-8") as dosya:
    ayarlar = json.load(dosya)

rezervasyon = pd.DataFrame([ayarlar["ornek_girdi"]])
olasilik = model.predict_proba(rezervasyon)[0, 1]
esik = ayarlar["karar_esigi"]
print(f"Iptal olasiligi: %{olasilik * 100:.0f}")
print("Iptal riski var" if olasilik >= esik else "Iptal riski dusuk", f"(esik %{esik * 100:.0f})")
