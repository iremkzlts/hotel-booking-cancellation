-- IS KURALI: Geciken ucus sayisi o gunun toplam ucusunu, 15 dakikadan fazla gecikenler de geciken ucuslari gecemez.
select FLT_DATE, APT_ICAO, FLT_ARR_1, FLT_ARR_1_DLY, FLT_ARR_1_DLY_15
from {{ ref('stg_eurocontrol') }}
where FLT_ARR_1_DLY > FLT_ARR_1
   or FLT_ARR_1_DLY_15 > FLT_ARR_1_DLY
