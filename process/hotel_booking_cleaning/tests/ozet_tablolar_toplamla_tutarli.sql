-- TUTARLILIK: Dashboard'un kullandigi uc ozet tablonun toplami fct_bookings ile ayni olmali.
-- Bir ozet tabloda rezervasyon kaybolursa dashboard'daki oranlar yanlis cikar.
with toplamlar as (
    select
        (select count(*) from {{ ref('fct_bookings') }})                              as rezervasyon,
        (select sum(is_canceled) from {{ ref('fct_bookings') }})                      as iptal,
        (select sum(total_bookings) from {{ ref('mart_monthly_cancellations') }})      as aylik,
        (select sum(canceled_bookings) from {{ ref('mart_monthly_cancellations') }})   as aylik_iptal,
        (select sum(total_bookings) from {{ ref('mart_weather_cancellations') }})      as hava,
        (select sum(total_bookings) from {{ ref('mart_flight_delay_cancellations') }}) as gecikme
)
select *
from toplamlar
where aylik <> rezervasyon
   or aylik_iptal <> iptal
   or hava <> rezervasyon
   or gecikme <> rezervasyon
