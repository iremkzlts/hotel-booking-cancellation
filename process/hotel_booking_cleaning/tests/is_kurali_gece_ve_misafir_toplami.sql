-- IS KURALI: Toplam gece = hafta sonu gecesi + hafta ici gecesi, toplam misafir = yetiskin + cocuk + bebek.
-- fct_bookings'te hesaplanan sutunlar kaynak sutunlarla tutarli olmali.
select booking_id
from {{ ref('fct_bookings') }}
where total_nights <> stays_in_weekend_nights + stays_in_week_nights
   or total_guests <> adults + children + babies
