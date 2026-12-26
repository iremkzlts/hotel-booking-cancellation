-- IS KURALI: Ayni bilgilere sahip satirlardan ilki asil kayittir (duplicate_rank = 1), digerleri kopya sayilir.
-- Kopyalar silinmez, is_duplicate ile isaretlenir. Isaret ile sira numarasi celismemeli.
select booking_id, duplicate_rank, is_duplicate
from {{ ref('int_hotel_bookings_flagged') }}
where is_duplicate <> (duplicate_rank > 1)
