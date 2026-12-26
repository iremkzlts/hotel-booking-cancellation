# Hotel Booking Cancellation Prediction and Analysis System

YBS305 Business Intelligence and Data Mining term project. We clean and combine three data sources with dbt, analyse hotel cancellations in a Looker Studio dashboard (Part 1), and build a model that predicts at booking time whether a reservation will be cancelled, served as a live web app (Part 2).

The data covers two Portuguese hotels, a city hotel in Lisbon and a resort hotel in the Algarve, from July 2015 to August 2017.

| | Link |
| --- | --- |
| **Live app (try the model)** | https://otel-iptal-tahmini.streamlit.app |
| **Model on Hugging Face** | https://huggingface.co/ElifUyr/otel-iptal-tahmini |
| **Dashboard (Looker Studio)** | https://datastudio.google.com/reporting/55dc2678-148c-459a-8ec7-e3a4e050e54b |
| **Model card** | [model/MODEL_KARTI.md](model/MODEL_KARTI.md) (in Turkish) |
| **Data dictionary** | [VERI_SOZLUGU.md](process/hotel_booking_cleaning/VERI_SOZLUGU.md) (in Turkish) |
| **dbt docs** | [docs/dbt_docs.html](docs/dbt_docs.html) (download and open in a browser) |

## Contents

1. [The problem](#1-the-problem)
2. [Results at a glance](#2-results-at-a-glance)
3. [How the project is built](#3-how-the-project-is-built)
4. [Data sources](#4-data-sources)
5. [dbt project: why these tables](#5-dbt-project-why-these-tables)
6. [Dashboard](#6-dashboard)
7. [The model: why these choices](#7-the-model-why-these-choices)
8. [Metrics: what each number means](#8-metrics-what-each-number-means)
9. [Testing](#9-testing)
10. [Deployment](#10-deployment)
11. [The live app](#11-the-live-app)
12. [How to run](#12-how-to-run)
13. [Repository structure](#13-repository-structure)
14. [Limitations, findings and ethics](#14-limitations-findings-and-ethics)
15. [References, use of AI tools and team contribution](#15-references)

---

## 1. The problem

* **Cost to the hotel:** 37.1% of the 119,208 bookings were cancelled. Their total value (daily price × nights) is about **16.7 million EUR**. Some rooms may have been resold, so this is not a net loss, but it shows the size of the problem.
* **A decision the hotel can act on:** if a risky booking is known early, the hotel can send a reminder, ask for confirmation or plan overbooking more carefully.
* **The data supports it:** every booking has a known outcome (`is_canceled`), so this is a **binary classification** problem that can be measured on past bookings.
* **Who uses it:** a front desk or revenue manager enters a booking and gets a cancellation probability and a warning.

---

## 2. Results at a glance

The model was tested on **17,394 bookings it never saw during training**.

| Metric | Our model | Baseline (always "not cancelled") |
| --- | --- | --- |
| ROC-AUC | **0.818** | 0.500 |
| Recall (cancellations caught) | **70.1%** | 0% |
| Precision (warnings that were correct) | **54.8%** | – |
| F1 | **0.615** | 0 |

Recall, precision and F1 are at the chosen decision threshold of 0.28 ([section 7](#decision-threshold-why-028-and-not-050)).

The result is stable: over 1,000 resamples of the test set ROC-AUC stays between **0.810 and 0.825**, and five different random splits give **0.819 to 0.826**. On future bookings (trained on data before April 2017) ROC-AUC is **0.754**, which is the realistic expectation for real use.

---

## 3. How the project is built

```mermaid
flowchart LR
    A[Kaggle hotel bookings] --> S[dbt staging<br>clean each source]
    B[Open-Meteo weather] --> S
    C[EUROCONTROL airport delays] --> S
    S --> I[dbt intermediate<br>flag duplicates]
    I --> M[dbt marts<br>fact, date and summary tables]
    M --> D[Looker Studio dashboard]
    M --> F[mart_model_features]
    F --> T[model training<br>4 methods compared]
    T --> K[saved model<br>joblib + settings]
    K --> W[Streamlit live app]
    K --> H[Hugging Face]
    D --> W
```

Every step is code in this repository, so the whole chain can be rebuilt from the raw files ([section 12](#12-how-to-run)). 110 dbt tests and 40 Python tests run automatically on every change ([section 9](#9-testing)).

---

## 4. Data sources

| Source | Content | Location |
| --- | --- | --- |
| **Kaggle Hotel Booking Demand** | 119,390 bookings, 2015-2017 | `data/raw/hotel_booking/` |
| **Open-Meteo** | Daily weather for Faro and Lisbon (temperature, precipitation, wind) | `data/raw/open_meteo/` |
| **EUROCONTROL** | Daily airport arrival delays for Faro (LPFR) and Lisbon (LPPT) | `data/raw/eurocontrol/` |

> **Assumption:** the booking data does not say where the hotels are. Resort Hotel is assumed to be in the Algarve (Faro) and City Hotel in Lisbon. Weather and airport data are joined to bookings using this mapping.

Why add weather and airport data? We wanted to check whether conditions on the arrival day (rain, flight delays) are linked to cancellations. The answer was "almost not" ([section 14](#14-limitations-findings-and-ethics)), which is itself a finding. Because these values are only known on the arrival day, they are used in the dashboard but **not in the model**.

---

## 5. dbt project: why these tables

The dbt project (DuckDB) has **13 models and 110 tests**, all passing. Details are in the [dbt README](process/hotel_booking_cleaning/README.md).

### Why three layers?

| Layer | Job | Why it is separate |
| --- | --- | --- |
| **Staging** | Cleans one source at a time: types, names, invalid rows | A problem in one source is fixed in one place, before it spreads |
| **Intermediate** | Marks exact duplicate rows (`is_duplicate`) without deleting them | Duplicates are a decision, not an error. Keeping them lets the dashboard show both views |
| **Marts** | Tables ready for a specific use | The dashboard and the model read simple, tested tables instead of repeating logic |

### Why each table exists

| Table | One row is | Why it exists | Used by |
| --- | --- | --- | --- |
| `stg_hotel_bookings` | a booking | Cleaned booking data | all later tables |
| `stg_weather` | a city and day | Cleaned weather data | `fct_bookings` |
| `stg_eurocontrol` | an airport and day | Cleaned airport delay data | `fct_bookings`, airport marts |
| `int_hotel_bookings_flagged` | a booking | Duplicate flag added | `fct_bookings` |
| `fct_bookings` | a booking | Central fact table: booking + weather + airport + revenue | all marts |
| `dim_date` | a day | Turkish month and weekday names, season, weekend flag | dashboard |
| `mart_monthly_cancellations` | hotel, month | Cancellation trend over time | dashboard page 1 |
| `mart_weather_cancellations` | hotel, rain, temperature band | Weather analysis | dashboard page 2 |
| `mart_flight_delay_cancellations` | hotel, delay day or not | Airport delay analysis | dashboard page 3 |
| `mart_airport_monthly_delay`, `mart_airport_delays`, `mart_yearly_delays` | airport and period | Delay trends | dashboard page 3 |
| `mart_model_features` | a non-duplicate booking | The 19 model inputs and the target, nothing else | model (Part 2) |

### Key cleaning decisions

| Decision | Reason |
| --- | --- |
| 1 row with negative price and 1 row with price above 1,000 EUR removed | Impossible or unrealistic values that would distort revenue totals |
| 180 rows with zero guests removed | A booking without guests is meaningless |
| 32,238 exact duplicate rows **kept but flagged** | There is no booking ID in the source, so identical rows may be real group bookings. The model uses non-duplicates only, so the same row cannot appear in both training and test data |

119,390 raw rows − 182 removed = **119,208 bookings** (37.1% cancelled). Without duplicates: **86,970 bookings** (27.3% cancelled).

---

## 6. Dashboard

The Looker Studio report has four pages: General Overview, Weather and Cancellation, Airport Delay Analysis, and Booking Characteristics. Screenshots are in `dashboard/`, and the report is also embedded in the live app.

**Why Looker Studio instead of Power BI?** It is free, runs in the browser, lets the whole team edit the same report, can be shared with one link, and can be embedded in the Streamlit app.

**Main figures** (checked against dbt queries): 119,208 bookings, 37.1% cancelled (City Hotel 41.8%, Resort Hotel 27.8%), average daily price 101.93 EUR, lost revenue 16.7 million EUR.

---

## 7. The model: why these choices

### Inputs: what the model may and may not see

The model only uses the **19 pieces of information known when the booking is made**: hotel, arrival month, how many days in advance, nights, guests, meal, market segment, distribution channel, customer type, deposit, room type, special requests, price and the guest's history.

| Left out | Why |
| --- | --- |
| `reservation_status`, `reservation_status_date`, `realized_revenue`, `lost_revenue` | They reveal the outcome (**data leakage**). A model using them would look perfect and be useless |
| `assigned_room_type`, `booking_changes`, `days_in_waiting_list` | Created after the booking |
| `required_car_parking_spaces` | None of the 7,306 bookings with a parking request was cancelled, which suggests it was recorded on arrival |
| `country` | May be updated at check-in, and judging guests by nationality is not ethical |
| Weather and airport data | Only known on the arrival day |

A dbt test fails if any of these columns enters the model table.

### Training setup

* **Split:** 60% training, 20% validation, 20% test, stratified so each part has the same cancellation rate, fixed seed for reproducibility.
* **Validation** is used to choose the model and the threshold. **Test** is used once at the end, only to measure. Choosing on the test set would make results look better than they are.
* **Preprocessing:** numbers are scaled, categories are one-hot encoded, unknown categories are ignored instead of crashing. Preprocessing and model are saved together as one scikit-learn `Pipeline`, so the app applies exactly the same steps.

### Why these four methods

| Method | Why we tried it |
| --- | --- |
| **Baseline** (always "not cancelled") | The minimum a model must beat. It scores 72.7% accuracy while catching no cancellation, which is why we do not judge models by accuracy |
| **Logistic regression** | Simple, fast and interpretable starting point |
| **Random forest** | Many decision trees voting; captures non-linear relations |
| **Gradient boosting** | Trees built one after another, each fixing the previous errors; usually strong on tabular data. Default and tuned versions |

### Results (test set, threshold 0.50)

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | Gini | 5-fold CV ROC-AUC |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Gradient boosting, tuned (selected)** | 0.799 | 0.694 | 0.473 | 0.563 | **0.818** | 0.636 | 0.822 ± 0.006 |
| Random forest | 0.800 | 0.715 | 0.445 | 0.549 | 0.816 | 0.632 | 0.820 ± 0.006 |
| Gradient boosting, default | 0.798 | 0.695 | 0.464 | 0.556 | 0.812 | 0.624 | 0.817 ± 0.005 |
| Logistic regression | 0.775 | 0.689 | 0.323 | 0.440 | 0.767 | 0.534 | 0.772 ± 0.004 |
| Baseline | 0.727 | 0.000 | 0.000 | 0.000 | 0.500 | 0.000 | 0.500 |

### Why tuned gradient boosting?

* It had the **highest validation ROC-AUC**, and the order did not change on the test set.
* It is clearly better than logistic regression (+0.051 ROC-AUC) and default gradient boosting (+0.006), and both differences hold over 1,000 resamples.
* Its difference from random forest (+0.002) is **not statistically clear**. We chose gradient boosting because it was slightly ahead on validation, and its file is smaller and its predictions faster, which matters for the live app.
* **Tuning:** `model/tune.py` tried 10 random settings with 3-fold cross-validation on training data only. Best: learning rate 0.03, 200 trees, 127 leaves.

### Decision threshold: why 0.28 and not 0.50?

The model outputs a probability. At 0.50 it caught only **47.3%** of cancellations. We chose **0.28**, the threshold with the highest F1 on validation data. On the test set it catches **70.1%** of cancellations, while precision falls from 69.4% to 54.8%. For a hotel, a reminder message is cheap and a missed cancellation is expensive, so catching more is worth some false alarms.

![Confusion matrix](model/karmasiklik_matrisi.png)

### What the model looks at most

![Feature importance](model/degisken_onemi.png)

We shuffled each input and measured how much ROC-AUC dropped. Booking **lead time** matters most, then **market segment**, **special requests**, customer type and price. Bookings made far in advance and through online travel agents or groups are riskier; guests with special requests cancel less. This shows association, not cause.

---

## 8. Metrics: what each number means

| Metric | Question it answers | Our value |
| --- | --- | --- |
| **Accuracy** | What share of all predictions is correct? Misleading alone, because 72.7% of bookings are not cancelled | 0.760 |
| **Precision** | When the model says "will cancel", how often is it right? | 0.548 |
| **Recall** | Of all real cancellations, how many did we catch? | 0.701 |
| **F1** | Balance of precision and recall (harmonic mean) | 0.615 |
| **ROC-AUC** | How well the model ranks cancellers above non-cancellers, independent of the threshold. 0.5 is random, 1 is perfect | 0.818 |
| **Gini** | ROC-AUC rescaled to 0-1: 2 × ROC-AUC − 1. Common in credit and risk models | 0.636 |
| **Calibration** | When the model says 30%, do about 30% cancel? | largest gap 4 points |

Accuracy, precision, recall and F1 are at threshold 0.28 on the test set.

---

## 9. Testing

We do not rely on one test result. The project is tested at three levels.

### Data tests (dbt, 110 tests)

* **Structure tests (91):** a column is filled, unique or one of the allowed values, for example `booking_id` unique and `is_canceled` 0 or 1.
* **Business rule and consistency tests (19, `process/hotel_booking_cleaning/tests/`):** they check meaning and relations between tables. Examples: cancellation flag matches the booking status; revenue = price × nights and realised + lost = total; joining weather and flights does not duplicate or lose rows; every arrival day has weather and flight data; the dashboard's summary tables add up to the fact table; no leakage column in the model table; a warning if the cancellation rate in the model table leaves 20-35%. We checked that these tests really fail on broken data.

### Model tests (10 tests, shown on the live app's "Model ve testler" page)

| Test | Question | Result |
| --- | --- | --- |
| Separate test set | How does the model do on unseen data? | ROC-AUC 0.818 |
| Comparison with simple rules | Is it better than looking at one input? | Best single rule 0.640, model 0.818 |
| Confidence interval | Is the result luck? | 95% range 0.810-0.825 over 1,000 resamples |
| Model difference | Is the chosen model really better? | Better than logistic regression and default boosting, similar to random forest |
| Different splits | Does the result depend on the split? | 0.819-0.826 over 5 random splits |
| 5-fold cross-validation | Is it stable inside training data? | 0.822 ± 0.006 |
| Time test | How will it do on future bookings? | 0.754 (trained before April 2017) |
| Threshold test | Which threshold is best? | Every threshold 0.10-0.90 tried on validation; best F1 at 0.28 |
| Calibration | Are the probabilities honest? | Largest gap 4 points |
| Segment test | Does it work for every customer group? | ROC-AUC above 0.73 in all 20 groups with 300+ bookings |

The model is weaker for last-minute, corporate, direct and offline-agent bookings, where cancellations are rare (9-15%): it still ranks well (ROC-AUC 0.73-0.76) but catches only 17-29% of their cancellations. It works best for group bookings (0.877). Code: `model/ek_testler.py`, results: `model/ek_testler/`.

### Code tests (pytest, 40 tests, `tests/`)

* **Data (12):** row count, no duplicate IDs, no missing inputs, no leakage, correct 60/20/20 split, no booking in two parts.
* **Model (16):** saved model loads and returns probabilities between 0 and 1, does not crash on unknown categories, settings file matches training; logic checks (an earlier booking is riskier, previous cancellations raise and special requests lower the risk); results can be recomputed from saved predictions.
* **App (12):** all four pages open without errors, no result before the button is pressed, the form returns a probability, wrong inputs show a warning, the model page shows all metrics and 10 tests.

### Automatic runs

[GitHub Actions](.github/workflows/testler.yml) installs the pinned packages and runs `dbt build` and `pytest` on every push and pull request. A pull request shows a green check only if all tests pass.

---

## 10. Deployment

```mermaid
flowchart LR
    R[GitHub main branch] -->|every merge| S[Streamlit Community Cloud<br>rebuilds the app]
    K[model/kayitli_model/] --> S
    K -->|uploaded| H[Hugging Face<br>ElifUyr/otel-iptal-tahmini]
```

* **What is deployed:** `model/kayitli_model/` holds three files. `iptal_modeli.joblib` is preprocessing and model in one pipeline. `esik.json` is the decision threshold. `ayarlar.json` lists the inputs, allowed category values, model settings, package versions and a sample input, so anyone can use the model without reading the code.
* **Live app:** hosted on Streamlit Community Cloud and connected to this repository. Every merge into `main` redeploys it automatically. The app **loads** the saved model and does not retrain it, so a prediction takes milliseconds. Packages are pinned in `app/requirements.txt` to the versions the model was trained with (`scikit-learn==1.10.0`).
* **Hugging Face:** the same model files, the settings file and a model card in Turkish are published at https://huggingface.co/ElifUyr/otel-iptal-tahmini. Example:

```python
import joblib, pandas as pd
from huggingface_hub import hf_hub_download

model = joblib.load(hf_hub_download("ElifUyr/otel-iptal-tahmini", "iptal_modeli.joblib"))
probability = model.predict_proba(pd.DataFrame([booking]))[:, 1]
at_risk = probability >= 0.28
```

Only load joblib files from sources you trust: opening them can run code.

* **Updating the model:** rerun the training scripts ([section 12](#12-how-to-run)), commit the new files in `model/kayitli_model/`, and the app updates after the merge. The Hugging Face files are uploaded again by hand.

---

## 11. The live app

https://otel-iptal-tahmini.streamlit.app (in Turkish). The app may need a minute to wake up after a quiet period.

| Page | What it shows |
| --- | --- |
| **Proje hakkında** (about the project) | The problem, model results, the baseline, how the project was built, why gradient boosting, with buttons to the other pages |
| **Tahmini dene** (try the model) | A form with an explanation for every field. After pressing *İptal riskini hesapla*, the cancellation probability, a warning and the inputs that change the prediction most appear below. Example bookings fill the form in one click |
| **Model ve testler** (model and tests) | All metrics for all models, the baseline definition, the threshold choice, the confusion matrix, the 10 model tests, segment results and feature importance |
| **Dashboard** | The Looker Studio report |

An accessibility menu offers larger text, high contrast, a plain font and reduced motion. The hotel drawing has 100 windows: each dark window is an expected cancellation among 100 similar bookings.

---

## 12. How to run

Python 3.12 or newer. From the repository root:

```bash
pip install -r requirements.txt -r app/requirements.txt

# 1. Data pipeline: builds 13 models and runs 110 tests (also rewrites data/processed/marts/)
cd process/hotel_booking_cleaning
dbt build --profiles-dir .
cd ../..

# 2. Model (each script prints its results)
python model/train.py            # compares 4 methods, saves the selected model
python model/tune.py             # optional: repeats the tuning search (slow)
python model/evaluate.py         # threshold, confusion matrix, calibration
python model/zaman_testi.py      # independent time test
python model/ek_testler.py       # 5 extra model tests (2-3 minutes)
python model/ayarlari_kaydet.py  # writes model/kayitli_model/ayarlar.json

# 3. Tests and app
python -m pytest tests -v
streamlit run app/app.py
```

All randomness uses a fixed seed, so the scripts reproduce the numbers in this README. To see the dbt docs locally: `dbt docs generate --profiles-dir .` and `dbt docs serve --profiles-dir .`.

**Data preparation notebooks (Google Colab).** The checks behind the cleaning decisions are in three notebooks that read the raw files directly from this repository. Open one and choose *Runtime → Restart and run all*:

* [Hotel bookings](https://colab.research.google.com/github/iremkzlts/hotel-booking-cancellation/blob/main/notebooks/otel_rezervasyon_projesi_anaveriseti.ipynb): missing values, duplicates, invalid values, outliers; ends by matching the dbt row count (119,208)
* [EUROCONTROL](https://colab.research.google.com/github/iremkzlts/hotel-booking-cancellation/blob/main/notebooks/eurocontrol_veri_incelemesi.ipynb): missing values, zero delays and outliers (1,586 daily rows)
* [Weather](https://colab.research.google.com/github/iremkzlts/hotel-booking-cancellation/blob/main/notebooks/hava_durumu_veri_incelemesi.ipynb): missing days, empty rainfall, duplicates, out-of-range values (1,586 daily rows)
* Team's Colab folder: https://drive.google.com/drive/folders/11qfyyOaEf_oipgr1Sr7U9jE-gKVuZ7yC

---

## 13. Repository structure

```text
.
├── .github/workflows/testler.yml   # runs dbt build and pytest on every change
├── data/
│   ├── raw/                        # original source files
│   └── processed/                  # cleaned data and mart tables (CSV)
├── notebooks/                      # data quality checks (Colab)
├── process/
│   ├── clean_eurocontrol.py        # EUROCONTROL cleaning script
│   └── hotel_booking_cleaning/     # dbt project (DuckDB)
│       ├── models/staging/ intermediate/ marts/
│       ├── tests/                  # 19 business rule tests
│       ├── README.md               # cleaning decisions, tests, dashboard
│       └── VERI_SOZLUGU.md         # data dictionaries
├── model/
│   ├── train.py  tune.py  evaluate.py  zaman_testi.py  ek_testler.py  ayarlari_kaydet.py
│   ├── kayitli_model/              # deployed model: iptal_modeli.joblib, esik.json, ayarlar.json
│   ├── ek_testler/                 # results of the 5 extra model tests
│   ├── MODEL_KARTI.md              # model card
│   └── *.csv, *.png                # comparison, predictions, CV, tuning, importance, thresholds, evaluation, calibration
├── app/
│   ├── app.py                      # entry point and navigation
│   ├── ortak.py                    # shared paths, number formats, page buttons
│   ├── gorsel.py  erisilebilirlik.py
│   ├── sayfalar/                   # ana_sayfa, tahmin, model_sonuclari, dashboard
│   └── requirements.txt            # pinned packages for the app
├── tests/                          # 40 pytest tests: data, model, app
├── huggingface/                    # model card and example published on Hugging Face
├── dashboard/                      # dashboard screenshots and dbt lineage graph
├── docs/dbt_docs.html              # dbt docs as a single page
├── .streamlit/config.toml          # app theme
└── requirements.txt
```

Data dictionaries: [hotel bookings](process/hotel_booking_cleaning/VERI_SOZLUGU.md#2-otel-rezervasyon-verisi-stg_hotel_bookings-ve-int_hotel_bookings_flagged), [weather](process/hotel_booking_cleaning/VERI_SOZLUGU.md#3-hava-durumu-verisi-stg_weather), [EUROCONTROL](process/hotel_booking_cleaning/VERI_SOZLUGU.md#4-havalimanı-gecikme-verisi-stg_eurocontrol), [marts](process/hotel_booking_cleaning/VERI_SOZLUGU.md#5-mart-tabloları), [model table and outputs](process/hotel_booking_cleaning/VERI_SOZLUGU.md#6-bölüm-2-model-için-notlar).

---

## 14. Limitations, findings and ethics

**Findings**

* Rain has almost no effect on cancellation rates (City Hotel 40.7% on rainy vs 42.0% on dry days; Resort Hotel 28.2% vs 27.7%).
* Days with an airport delay record are almost all City Hotel bookings, so comparisons without the hotel split are misleading. "No delay record" means no EUROCONTROL data for that day, not that there was no delay. Faro (LPFR) data is sparse.
* Cancellation rates depend on duplicates: 37.1% with all rows, 27.3% without.
* The cancellation rate rose from 20% to 32% over the years, which is why the model is weaker on future bookings.

**Limitations**

* Two hotels and 2015-2017 only; hotel locations are an assumption.
* Some flagged duplicates may be real separate bookings.
* All findings and feature importances are associations, not causes.
* The model will age and should be retrained regularly with new data.

**Ethics**

* The data contains no names or contact details. Using real customer data would require KVKK (Turkish data protection law) compliance.
* Country is not used, so guests are not judged by nationality.
* The prediction is a warning, not a decision: a booking should not be refused or priced differently based on it alone.

---

## 15. References

* **Hotel bookings:** Antonio, N., de Almeida, A., & Nunes, L. (2019). Hotel booking demand datasets. *Data in Brief*, 22, 41-49. https://doi.org/10.1016/j.dib.2018.11.126. File downloaded from Kaggle: https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand
* **Weather:** Zippenfenig, P. (2023). Open-Meteo.com Weather API. Zenodo. https://doi.org/10.5281/ZENODO.7970649. Data licensed under CC BY 4.0, downloaded from the Historical Weather API: https://open-meteo.com/en/docs/historical-weather-api
* **Airport delays:** EUROCONTROL, Airport Arrival ATFM Delay Dataset. https://www.ansperformance.eu/reference/dataset/airport-arrival-atfm-delay/

## Use of AI Tools

We used Claude (Anthropic) as an assistant in Part 2 for drafting code and documentation, finding errors and checking results. The team ran the code, reviewed the changes and is responsible for the final work.

## Team Member Contribution

### Part 1

* **Esma:** Hotel booking data: dbt staging and intermediate layers, cleaning decisions, tests, dbt README, dashboard page 1.
* **Zehra:** Weather data: `stg_weather`, tests, data dictionary, dashboard page 2.
* **İrem:** EUROCONTROL data: `stg_eurocontrol`, airport marts, data dictionary, repository management, dashboard page 3.
* **Elif:** Mart layer (`dim_date`, `fct_bookings`, summary marts), mart data dictionary, Looker Studio report setup.

### Part 2

* **Esma:** Model input table (`mart_model_features`) and its tests, 12 business rule dbt tests, data dictionary, dbt docs, README.
* **Elif:** Model training and comparison, tuning, cross-validation, feature importance, 40 automated tests with GitHub Actions, Hugging Face publication, hotel booking data notebook, Looker Studio updates.
* **Zehra:** Model evaluation, decision threshold, model card, independent time test, 5 extra model tests (confidence interval, model difference, different splits, segments, simple rules), weather data notebook.
* **İrem:** Streamlit app and its redesign after feedback (project page, form-first prediction, model and tests page), deployment, saved model folder and settings file, dashboard integration, EUROCONTROL data notebook.
