select c.campaign_id,c.campaign_name,cl.client_name,p.platform_name,
sum(f.impressions) impressions,sum(f.clicks) clicks,sum(f.spend) spend,sum(f.conversions) conversions,
sum(f.attributed_revenue) attributed_revenue,
case when sum(f.impressions)>0 then sum(f.clicks)::numeric/sum(f.impressions) end ctr,
case when sum(f.spend)>0 then sum(f.attributed_revenue)/sum(f.spend) end roas
from {{ ref('stg_ad_daily_performance') }} f
join source.ads a using(ad_id) join source.campaigns c using(campaign_id)
join source.clients cl using(client_id) join source.platforms p using(platform_id)
group by c.campaign_id,c.campaign_name,cl.client_name,p.platform_name
