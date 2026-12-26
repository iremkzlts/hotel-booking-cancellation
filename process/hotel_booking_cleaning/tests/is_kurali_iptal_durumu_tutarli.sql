-- IS KURALI: Bir rezervasyon ancak son durumu 'Canceled' (iptal) veya 'No-Show' (gelmedi) ise iptal sayilir.
-- Hedef degisken (is_canceled) ile rezervasyonun son durumu birbiriyle celismemeli.
-- Bu sorgu satir dondururse test BASARISIZ olur.
select booking_id, is_canceled, reservation_status
from {{ ref('stg_hotel_bookings') }}
where (is_canceled = 1) <> (reservation_status in ('Canceled', 'No-Show'))
