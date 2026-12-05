select au.audience_id,au.audience_name,au.age_group,au.location,au.interest_category,
sum(f.impressions) impressions,sum(f.clicks) clicks,sum(f.spend) spend,sum(f.conversions) conversions,
case when sum(f.impressions)>0 then sum(f.clicks)::numeric/sum(f.impressions) end ctr
from {{ ref('stg_ad_audience_performance') }} f join source.audiences au using(audience_id)
group by au.audience_id,au.audience_name,au.age_group,au.location,au.interest_category
