-- KAPSAM: Takvim tablosu (dim_date) butun varis gunlerini icermeli.
-- Eksik gun olursa dashboard'daki ay ve mevsim kirilimlarinda o rezervasyonlar kaybolur.
select f.booking_id, f.arrival_date
from {{ ref('fct_bookings') }} as f
left join {{ ref('dim_date') }} as d on f.arrival_date = d.date_day
where d.date_day is null
