-- IS KURALI: Rezervasyon geliri = gunluk fiyat x gece sayisi.
-- Iptal edilmeyen rezervasyonun geliri gerceklesen gelire, iptal edilenin geliri kayip gelire yazilir.
-- Ikisinin toplami her zaman rezervasyon gelirine esit olmali. Dashboard'daki 16,7 milyon euro bu hesaba dayanir.
select booking_id, adr, total_nights, booking_revenue, realized_revenue, lost_revenue
from {{ ref('fct_bookings') }}
where abs(booking_revenue - adr * total_nights) > 0.01
   or abs(realized_revenue + lost_revenue - booking_revenue) > 0.01
   or (is_canceled = 1 and realized_revenue <> 0)
   or (is_canceled = 0 and lost_revenue <> 0)
