select report_date, sum(impressions) as impressions, sum(clicks) as clicks, sum(spend) as spend,
sum(conversions) as conversions, sum(attributed_revenue) as attributed_revenue,
case when sum(impressions)>0 then sum(clicks)::numeric/sum(impressions) end as ctr,
case when sum(clicks)>0 then sum(spend)/sum(clicks) end as cpc,
case when sum(impressions)>0 then sum(spend)*1000/sum(impressions) end as cpm,
case when sum(clicks)>0 then sum(conversions)::numeric/sum(clicks) end as conversion_rate,
case when sum(conversions)>0 then sum(spend)/sum(conversions) end as cpa,
case when sum(spend)>0 then sum(attributed_revenue)/sum(spend) end as roas
from {{ ref('stg_ad_daily_performance') }} group by report_date
