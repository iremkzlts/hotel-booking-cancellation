-- mart_model_features, fct_bookings'teki kopya olmayan rezervasyonlarla ayni sayida satir icermeli.
-- Bu sorgu satir dondururse test BASARISIZ olur.
with sayilar as (
    select
        (select count(*) from {{ ref('mart_model_features') }})                 as ozellik_satiri,
        (select count(*) from {{ ref('fct_bookings') }} where not is_duplicate) as beklenen_satir
)
select *
from sayilar
where ozellik_satiri <> beklenen_satir
