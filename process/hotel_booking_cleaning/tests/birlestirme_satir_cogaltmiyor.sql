-- TUTARLILIK: fct_bookings, otel verisine hava durumu ve havalimani verisini left join ile ekler.
-- Birlestirme satir cogaltmamali ve kaybetmemeli: satir sayisi staging ile ayni, her rezervasyon bir kez olmali.
with sayilar as (
    select
        (select count(*) from {{ ref('stg_hotel_bookings') }})          as staging_satiri,
        (select count(*) from {{ ref('fct_bookings') }})                as fct_satiri,
        (select count(distinct booking_id) from {{ ref('fct_bookings') }}) as farkli_rezervasyon
)
select *
from sayilar
where fct_satiri <> staging_satiri
   or farkli_rezervasyon <> fct_satiri
