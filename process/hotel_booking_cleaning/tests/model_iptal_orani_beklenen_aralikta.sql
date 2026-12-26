-- DAGILIM KONTROLU (uyari): Model tablosunda iptal orani %20 ile %35 arasinda olmali (bugun %27,3).
-- Veri yenilendiginde oran bu araligin disina cikarsa model yeniden egitilmeden kullanilmamali.
{{ config(severity = 'warn') }}

select avg(is_canceled) as iptal_orani
from {{ ref('mart_model_features') }}
having avg(is_canceled) not between 0.20 and 0.35
