select campaign_budget_id, campaign_id, report_date, allocated_budget, actual_spend,
case when allocated_budget > 0 then actual_spend / allocated_budget end as budget_utilization
from silver.campaign_daily_budget
