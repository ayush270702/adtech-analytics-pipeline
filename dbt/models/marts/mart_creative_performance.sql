select a.creative_type,a.placement,sum(f.impressions) impressions,sum(f.clicks) clicks,
sum(f.spend) spend,sum(f.conversions) conversions,
case when sum(f.impressions)>0 then sum(f.clicks)::numeric/sum(f.impressions) end ctr,
case when sum(f.spend)>0 then sum(f.attributed_revenue)/sum(f.spend) end roas
from {{ ref('stg_ad_daily_performance') }} f join source.ads a using(ad_id)
group by a.creative_type,a.placement
