-- IS KURALI: Misafire ayirtilan odadan farkli bir oda verildiyse is_room_changed dogru olmali.
select booking_id, reserved_room_type, assigned_room_type, is_room_changed
from {{ ref('fct_bookings') }}
where is_room_changed <> (reserved_room_type <> assigned_room_type)
