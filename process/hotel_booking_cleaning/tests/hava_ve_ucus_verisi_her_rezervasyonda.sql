-- KAPSAM: Her rezervasyonun varis gunu icin otelin sehrinde hava durumu ve havalimaninda ucus kaydi bulunmali.
-- Bos kalan satir, iki veri kaynaginin tarih araliklarinin uyusmadigini gosterir.
select booking_id, hotel, arrival_date
from {{ ref('fct_bookings') }}
where temp_mean_c is null
   or airport_arrivals is null
