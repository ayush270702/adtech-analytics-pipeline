"""Generate deterministic, repeatable synthetic advertising facts in PostgreSQL."""
import os
from datetime import date, timedelta, datetime, timezone
from decimal import Decimal
import psycopg
from dotenv import load_dotenv

load_dotenv()
DSN = dict(dbname=os.getenv("POSTGRES_DB", "media_ads"), user=os.getenv("POSTGRES_USER", "ads_admin"),
           password=os.environ["POSTGRES_PASSWORD"], host=os.getenv("POSTGRES_HOST", "localhost"),
           port=int(os.getenv("POSTGRES_PORT", "5432")))
START = date.fromisoformat(os.getenv("DEMO_START_DATE", "2026-11-01"))
DAYS = int(os.getenv("DEMO_DAYS", "30"))

def main():
    now = datetime.now(timezone.utc)
    with psycopg.connect(**DSN) as conn:
        ads = [r[0] for r in conn.execute("SELECT ad_id FROM source.ads ORDER BY ad_id").fetchall()]
        audiences = [r[0] for r in conn.execute("SELECT audience_id FROM source.audiences ORDER BY audience_id").fetchall()]
        campaigns = conn.execute("SELECT campaign_id, total_budget FROM source.campaigns ORDER BY campaign_id").fetchall()
        if not ads or not audiences or not campaigns:
            raise RuntimeError("Reference seed data missing. Apply sql/002_seed_reference_data.sql first.")
        for offset in range(DAYS):
            day = START + timedelta(days=offset)
            daily_campaign_spend = {}
            for ad_id in ads:
                impressions = 9000 + ad_id * 137 + offset * 91
                clicks = max(1, int(impressions * (0.035 + (ad_id % 3) * 0.004)))
                conversions = max(1, int(clicks * (0.045 + (ad_id % 2) * 0.012)))
                spend = Decimal(clicks * (2.15 + (ad_id % 4) * 0.37)).quantize(Decimal("0.01"))
                revenue = (Decimal(conversions) * Decimal(310 + ad_id * 19)).quantize(Decimal("0.01"))
                views = int(impressions * (0.55 if ad_id in (2, 6, 7) else 0.08))
                conn.execute("""INSERT INTO source.ad_daily_performance
                    (ad_id,report_date,impressions,clicks,spend,conversions,attributed_revenue,video_views,source_updated_at)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT(ad_id,report_date) DO UPDATE SET impressions=EXCLUDED.impressions,
                    clicks=EXCLUDED.clicks,spend=EXCLUDED.spend,conversions=EXCLUDED.conversions,
                    attributed_revenue=EXCLUDED.attributed_revenue,video_views=EXCLUDED.video_views,
                    source_updated_at=EXCLUDED.source_updated_at,updated_at=CURRENT_TIMESTAMP""",
                    (ad_id, day, impressions, clicks, spend, conversions, revenue, views, now))
                campaign_id = conn.execute("SELECT campaign_id FROM source.ads WHERE ad_id=%s", (ad_id,)).fetchone()[0]
                daily_campaign_spend[campaign_id] = daily_campaign_spend.get(campaign_id, Decimal("0")) + spend
                for audience_id in audiences:
                    share = Decimal("1") / Decimal(len(audiences))
                    ai = int(impressions * float(share))
                    ac = int(clicks * float(share))
                    av = int(conversions * float(share))
                    asp = (spend * share).quantize(Decimal("0.01"))
                    conn.execute("""INSERT INTO source.ad_audience_performance
                      (ad_id,audience_id,report_date,impressions,clicks,spend,conversions,source_updated_at)
                      VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                      ON CONFLICT(ad_id,audience_id,report_date) DO UPDATE SET impressions=EXCLUDED.impressions,
                      clicks=EXCLUDED.clicks,spend=EXCLUDED.spend,conversions=EXCLUDED.conversions,
                      source_updated_at=EXCLUDED.source_updated_at,updated_at=CURRENT_TIMESTAMP""",
                      (ad_id,audience_id,day,ai,ac,asp,av,now))
            for campaign_id, budget in campaigns:
                allocated = (Decimal(budget) / Decimal(DAYS)).quantize(Decimal("0.01"))
                actual = daily_campaign_spend.get(campaign_id, Decimal("0"))
                conn.execute("""INSERT INTO source.campaign_daily_budget
                  (campaign_id,report_date,allocated_budget,actual_spend,source_updated_at)
                  VALUES (%s,%s,%s,%s,%s)
                  ON CONFLICT(campaign_id,report_date) DO UPDATE SET allocated_budget=EXCLUDED.allocated_budget,
                  actual_spend=EXCLUDED.actual_spend,source_updated_at=EXCLUDED.source_updated_at,
                  updated_at=CURRENT_TIMESTAMP""", (campaign_id,day,allocated,actual,now))
    print(f"Generated/upserted {DAYS} dates for {len(ads)} ads and {len(audiences)} audiences from {START}.")

if __name__ == "__main__":
    main()
