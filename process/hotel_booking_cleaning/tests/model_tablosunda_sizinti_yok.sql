-- VERI SIZINTISI: Modelin girdi tablosunda rezervasyon aninda bilinmeyen veya sonucu ele veren sutun olmamali.
-- Ornegin reservation_status 'Canceled' yazar; modele girerse model sonucu ezberler.
-- Ulke (country) ayrimcilik riski nedeniyle bilerek cikarildi.
select column_name
from information_schema.columns
where table_name = 'mart_model_features'
  and column_name in ('reservation_status', 'reservation_status_date', 'assigned_room_type', 'is_room_changed',
                      'booking_changes', 'days_in_waiting_list', 'required_car_parking_spaces',
                      'realized_revenue', 'lost_revenue', 'country', 'agent', 'company', 'is_duplicate')
