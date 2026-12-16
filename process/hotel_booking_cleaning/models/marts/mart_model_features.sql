{{ config(
    materialized = 'table',
    post_hook = "copy {{ this }} to '../../data/processed/marts/mart_model_features.csv' (header, delimiter ',')"
) }}

-- mart_model_features: iptal tahmin modelinin egitim tablosu (Bolum 2).
-- Her satir kopya olmayan bir rezervasyon.
-- Kural: sadece rezervasyon aninda bilindigi kabul edilen sutunlar alinir.
-- Disarida birakilan sutunlar ve gerekceleri VERI_SOZLUGU.md bolum 6'da.

select
    -- Model girdisi DEGIL: kimlik ve zamana gore egitim/test ayirma
    booking_id,
    arrival_date,

    -- Hedef degisken
    is_canceled,

    -- Otel ve konaklama
    hotel,
    arrival_month,
    lead_time,
    stays_in_weekend_nights,
    stays_in_week_nights,

    -- Misafir
    adults,
    children,
    babies,
    is_repeated_guest,
    previous_cancellations,
    previous_bookings_not_canceled,

    -- Rezervasyon sekli
    meal,
    market_segment,
    distribution_channel,
    customer_type,
    deposit_type,
    reserved_room_type,
    total_of_special_requests,

    -- Fiyat
    adr

from {{ ref('fct_bookings') }}
where not is_duplicate
order by booking_id
