# Hotel Booking Cancellation Prediction and Analysis System

YBS305 term project, covering the data pipeline, dbt models and dashboard (Part 1) and the cancellation prediction model (Part 2). The project studies cancellations of two Portuguese hotels (a city hotel in Lisbon and a resort hotel in the Algarve) and enriches the Kaggle Hotel Booking Demand data with daily weather and airport delay data.

**Live app (Streamlit):** https://otel-iptal-tahmini.streamlit.app

**Dashboard (Looker Studio):** [https://datastudio.google.com/reporting/55dc2678-148c-459a-8ec7-e3a4e050e54b](https://datastudio.google.com/reporting/55dc2678-148c-459a-8ec7-e3a4e050e54b)

---

## Project Goal Part 1

Clean and combine three data sources with dbt (staging, intermediate, marts), test them, document them, and present the results in a dashboard.

## Project Goal Part 2

Predict whether a booking will be cancelled (`is_canceled`) and serve the model in a Streamlit app. The app is live at https://otel-iptal-tahmini.streamlit.app.

### Why This Problem?

* **Cost to the hotel:** 37.1% of the bookings in the data were cancelled. Their total value (price x nights) is about 16.7 million EUR. Some of these rooms may have been resold, so this is not a net loss.
* **A decision the hotel can act on:** if a risky booking is known early, the hotel can send a reminder or ask for confirmation.
* **The data supports it:** every booking has a known outcome (`is_canceled`), so this is a binary classification problem that can be measured on past bookings.

---

## Data Sources

| Source | Content | Location |
| --- | --- | --- |
| **Kaggle Hotel Booking Demand** | 119,390 bookings, 2015-2017 | `data/raw/hotel_booking/` |
| **Open-Meteo** | Daily weather for Faro and Lisbon (temperature, precipitation, wind) | `data/raw/open_meteo/` |
| **EUROCONTROL** | Daily airport arrival delays for Faro (LPFR) and Lisbon (LPPT), 2015-2017 | `data/raw/eurocontrol/` |

> **Assumption:** The booking data does not state where the hotels are. Resort Hotel is assumed to be in the Algarve (Faro) and City Hotel in Lisbon. Weather and airport data are joined to bookings using this mapping.

---

## Repository Structure

```text
.
├── data/
│   ├── raw/                  # original source files
│   └── processed/            # cleaned data and mart tables (CSV)
├── notebooks/                # data quality checks (Colab notebooks)
├── process/
│   ├── clean_eurocontrol.py  # EUROCONTROL cleaning script
│   └── hotel_booking_cleaning/ # dbt project (DuckDB)
│       ├── models/staging/
│       ├── models/intermediate/
│       ├── models/marts/
│       ├── tests/
│       └── VERI_SOZLUGU.md  # data dictionaries
├── model/
│   ├── train.py              # model training and comparison
│   ├── tune.py               # hyperparameter search
│   ├── evaluate.py           # threshold selection and evaluation
│   ├── zaman_testi.py        # independent time check (result in zaman_testi.csv)
│   ├── MODEL_KARTI.md        # model card
│   ├── ayarlari_kaydet.py    # writes the settings file of the saved model
│   ├── kayitli_model/        # saved model: iptal_modeli.joblib, esik.json, ayarlar.json
│   ├── sonuclar.csv          # comparison table
│   ├── tahminler.csv         # validation and test probabilities
│   ├── ayar_denemeleri.csv   # tuning trials
│   ├── capraz_dogrulama.csv  # 5-fold cross-validation results
│   ├── degisken_onemi.*      # feature importance (table and chart)
│   ├── esik_tablosu.csv      # metrics at each threshold
│   ├── degerlendirme.csv     # final test results
│   ├── kalibrasyon.csv       # predicted vs actual cancellation rates
│   └── karmasiklik_matrisi.png # confusion matrix
├── app/
│   ├── app.py                # entry point and page navigation
│   ├── erisilebilirlik.py    # accessibility menu
│   ├── gorsel.py             # hotel illustration
│   ├── requirements.txt      # packages used by the app
│   └── sayfalar/             # prediction, dashboard and model results pages
├── .streamlit/config.toml    # app theme
├── dashboard/                # dashboard screenshots and dbt lineage graph
├── docs/dbt_docs.html        # dbt docs as a single page
├── requirements.txt
└── README.md

```

---

## dbt Project

The project has 13 models and 98 data tests (all passing).

| Layer | Models |
| --- | --- |
| **Staging** | `stg_hotel_bookings`, `stg_weather`, `stg_eurocontrol` |
| **Intermediate** | `int_hotel_bookings_flagged` (marks exact duplicate rows with `is_duplicate`) |
| **Marts** | `dim_date`, `fct_bookings`, `mart_monthly_cancellations`, `mart_weather_cancellations`, `mart_flight_delay_cancellations`, `mart_airport_delays`, `mart_yearly_delays`, `mart_airport_monthly_delay`, `mart_model_features` (Part 2 model input) |

### Key Cleaning Decisions:

* 1 row with a negative adr and 1 row with adr above 1000 were removed.
* 180 rows with zero guests were removed (119,208 bookings remain).
* 32,238 exact duplicate rows were kept but flagged with `is_duplicate`.
* Details are in the [dbt README](process/hotel_booking_cleaning/README.md).

### dbt Docs

[docs/dbt_docs.html](docs/dbt_docs.html) contains the model and column descriptions, tests and the lineage graph. GitHub does not display HTML files: download it and open it in a browser.

---

## How to Run

```bash
pip install -r requirements.txt
cd process/hotel_booking_cleaning
dbt run
dbt test
dbt docs generate
dbt docs serve

```

*(Note: `dbt run` also rewrites the mart CSV files in `data/processed/marts/`.)*

### Data Preparation Notebooks (Google Colab)

The data quality checks behind the dbt cleaning decisions (missing values, duplicates, invalid values, outliers) are documented in [notebooks/otel_rezervasyon_projesi_anaveriseti.ipynb](notebooks/otel_rezervasyon_projesi_anaveriseti.ipynb). It reads the raw CSV directly from this repository and ends with a check that the cleaned row count matches the dbt staging model (119,208 rows).

- [Open the hotel booking notebook in Colab](https://colab.research.google.com/github/iremkzlts/hotel-booking-cancellation/blob/main/notebooks/otel_rezervasyon_projesi_anaveriseti.ipynb) and choose *Runtime → Restart and run all*. No file upload is needed.
- [Open the EUROCONTROL notebook in Colab](https://colab.research.google.com/github/iremkzlts/hotel-booking-cancellation/blob/main/notebooks/eurocontrol_veri_incelemesi.ipynb): missing values, zero delays and outliers in the Faro and Lisbon airport data (1,586 daily rows).
- [Open the weather notebook in Colab](https://colab.research.google.com/github/iremkzlts/hotel-booking-cancellation/blob/main/notebooks/hava_durumu_veri_incelemesi.ipynb): missing days, zero and empty rainfall values, duplicates and out-of-range values in the Faro and Lisbon weather data (1,586 daily rows).
- Team's Colab folder (Google Drive): https://drive.google.com/drive/folders/11qfyyOaEf_oipgr1Sr7U9jE-gKVuZ7yC

---

## Dashboard

The Looker Studio report has four pages: General Overview, Weather and Cancellation, Airport Delay Analysis, and Booking Characteristics. Screenshots are in the `dashboard/` folder and are shown in the dbt README.

**Why Looker Studio instead of Power BI?** It is free, runs in the browser, lets the whole team edit the same report, and can be shared with one link and embedded in the Streamlit app.

---

## Main Figures (Verified against dbt queries)

* Total Bookings: **119,208**
* Overall Cancellation Rate: **37.1%** (City Hotel 41.8%, Resort Hotel 27.8%)
* Cancellation rate without duplicate rows (used by the model): **27.3%**
* Average Daily Rate: **101.93 EUR**

---

## Model Training (Part 2)

```bash
pip install -r requirements.txt
python model/train.py
```

The script reads `mart_model_features.csv` (86,970 non-duplicate bookings, 19 inputs) and compares three algorithms with a baseline that always predicts "not cancelled". Data is split 60% training, 20% validation, 20% test. The model is selected on validation ROC-AUC; the test set is not used for selection.

| Model (test set, threshold 0.5) | Accuracy | Precision | Recall | F1 | ROC-AUC |
| --- | --- | --- | --- | --- | --- |
| Baseline (never cancelled) | 0.727 | 0.000 | 0.000 | 0.000 | 0.500 |
| Logistic regression | 0.775 | 0.689 | 0.323 | 0.440 | 0.767 |
| Random forest | 0.800 | 0.715 | 0.445 | 0.549 | 0.816 |
| Gradient boosting (default) | 0.798 | 0.695 | 0.464 | 0.556 | 0.812 |
| **Gradient boosting (tuned, selected)** | 0.799 | 0.694 | 0.473 | 0.563 | 0.818 |

* **Tuning:** `model/tune.py` tries 10 random settings with 3-fold cross-validation on the training data only. The best settings are written into `train.py`.
* **Cross-validation:** the selected model scores a ROC-AUC of 0.822 ± 0.006 over 5 folds of the training data.
* **Time check:** trained on arrivals before April 2017 and tested on later arrivals, the selected model reaches 0.754 (default gradient boosting 0.761, random forest 0.760). Performance on future bookings is expected to be lower than in the random split, and the gain from tuning does not carry over to this check.

![Feature importance](model/degisken_onemi.png)

The chart shows how much ROC-AUC drops on the validation set when a column is shuffled. It shows association with the prediction, not cause.

---

## Model Evaluation (Part 2)

```bash
python model/evaluate.py
```

The decision threshold is **0.28**, the value with the highest F1 on the validation set. On the test set it catches 70.1% of cancellations (47.3% at the default 0.50), while precision falls from 69.4% to 54.8% and accuracy from 79.9% to 76.0%. On later arrivals (time check) recall is 58.2% and ROC-AUC 0.754. Repeating the tuning and threshold selection with pre-April 2017 data only (`model/zaman_testi.py`) gives the same ROC-AUC.

Purpose, data, metrics, limitations and ethics are in the [model card](model/MODEL_KARTI.md) (in Turkish).

![Confusion matrix](model/karmasiklik_matrisi.png)

---

## Streamlit App (Part 2)

Live at https://otel-iptal-tahmini.streamlit.app. The app has three pages (in Turkish):

* **Tahmin (prediction):** enter a booking and see its cancellation probability. The hotel has 100 windows; each dark window stands for an expected cancellation among 100 similar bookings. Example bookings and the inputs that change the prediction most are included.
* **Dashboard:** the Looker Studio report, embedded in the app.
* **Model sonuçları (model results):** test results, most influential inputs and the compared models.

An accessibility menu offers larger text, high contrast, a plain font and reduced motion. The app loads the saved model and threshold from `model/`; it does not retrain. It is hosted on Streamlit Community Cloud and may need a moment to wake up after a quiet period.

To run it locally (Python 3.12 or newer):

```bash
pip install -r app/requirements.txt
streamlit run app/app.py
```

---

## Data Dictionaries

* [Hotel bookings](process/hotel_booking_cleaning/VERI_SOZLUGU.md#2-otel-rezervasyon-verisi-stg_hotel_bookings-ve-int_hotel_bookings_flagged)
* [Weather](process/hotel_booking_cleaning/VERI_SOZLUGU.md#3-hava-durumu-verisi-stg_weather)
* [EUROCONTROL](process/hotel_booking_cleaning/VERI_SOZLUGU.md#4-havalimanı-gecikme-verisi-stg_eurocontrol)
* [Mart layer](process/hotel_booking_cleaning/VERI_SOZLUGU.md#5-mart-tabloları)
* [Model table and model outputs](process/hotel_booking_cleaning/VERI_SOZLUGU.md#6-bölüm-2-model-için-notlar)

---

## Limitations & Findings

* Findings describe associations, not causes.
* Weather and airport delays are not known at booking time.
* Rain has almost no effect on cancellation rates (City Hotel 40.7% on rainy vs 42.0% on dry days; Resort Hotel 28.2% vs 27.7%).
* Days with an airport delay record are almost all City Hotel bookings, so comparisons without the hotel split are misleading.
* "No delay record" means no EUROCONTROL data exists for that day, not that there was no delay.
* Faro (LPFR) delay data is sparse.
* Cancellation rates depend on duplicates: 37.1% with all rows, about 27.3% when duplicates are removed.
* The Part 2 model does not use `reservation_status`, `reservation_status_date`, `realized_revenue` or `lost_revenue` because they reveal the outcome (data leakage). All excluded columns and reasons are in the [data dictionary](process/hotel_booking_cleaning/VERI_SOZLUGU.md#6-bölüm-2-model-için-notlar).

---

## References

* **Hotel bookings:** Antonio, N., de Almeida, A., & Nunes, L. (2019). Hotel booking demand datasets. *Data in Brief*, 22, 41-49. https://doi.org/10.1016/j.dib.2018.11.126. File downloaded from Kaggle: https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand
* **Weather:** Zippenfenig, P. (2023). Open-Meteo.com Weather API. Zenodo. https://doi.org/10.5281/ZENODO.7970649. Data licensed under CC BY 4.0, downloaded from the Historical Weather API: https://open-meteo.com/en/docs/historical-weather-api
* **Airport delays:** EUROCONTROL, Airport Arrival ATFM Delay Dataset. https://www.ansperformance.eu/reference/dataset/airport-arrival-atfm-delay/

---
## Use of AI Tools

We used Claude (Anthropic) as an assistant in Part 2 for drafting code and documentation, finding errors and checking results. The team ran the code, reviewed the changes and is responsible for the final work.

---
## Team Member Contribution

### Part 1

* **Esma:** Hotel booking data: dbt staging and intermediate layers, cleaning decisions, tests, dbt README, dashboard page 1.
* **Zehra:** Weather data: `stg_weather`, tests, data dictionary, dashboard page 2.
* **İrem:** EUROCONTROL data: `stg_eurocontrol`, airport marts, data dictionary, repository management, dashboard page 3.
* **Elif:** Mart layer (`dim_date`, `fct_bookings`, summary marts), mart data dictionary, Looker Studio report setup.

### Part 2

* **Esma:** Model input table (`mart_model_features`), its tests, data dictionary and documentation updates.
* **Elif:** Model training and comparison, tuning, cross-validation, feature importance (`model/`), hotel booking data notebook.
* **Zehra:** Model evaluation, decision threshold, model card, independent time test, weather data notebook.
* **İrem:** Streamlit app, deployment, dashboard integration, EUROCONTROL data notebook.
