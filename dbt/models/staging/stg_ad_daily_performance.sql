select performance_id, ad_id, report_date, impressions, clicks, spend, conversions, attributed_revenue, video_views,
case when impressions > 0 then clicks::numeric / impressions end as ctr,
case when clicks > 0 then spend / clicks end as cpc,
case when impressions > 0 then spend * 1000 / impressions end as cpm,
case when clicks > 0 then conversions::numeric / clicks end as conversion_rate,
case when conversions > 0 then spend / conversions end as cpa,
case when spend > 0 then attributed_revenue / spend end as roas
from silver.ad_daily_performance
