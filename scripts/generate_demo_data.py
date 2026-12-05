import os
from datetime import date, datetime, timezone
import psycopg
from dotenv import load_dotenv
load_dotenv()
DSN=dict(dbname=os.getenv('POSTGRES_DB','media_ads'),user=os.getenv('POSTGRES_USER','ads_admin'),password=os.environ['POSTGRES_PASSWORD'],host=os.getenv('POSTGRES_HOST','localhost'),port=int(os.getenv('POSTGRES_PORT','5432')))
AUDIENCES=[('Young Urban Professionals','25-34','All','Maharashtra','Technology'),('College Students','18-24','All','India','Education'),('Fitness Enthusiasts','25-34','All','India','Fitness'),('Family Grocery Shoppers','35-44','All','Maharashtra','Groceries'),('Business Decision Makers','35-44','All','India','Business'),('Premium Lifestyle Buyers','25-44','All','India','Luxury')]
def main():
 now=datetime.now(timezone.utc)
 with psycopg.connect(**DSN) as conn:
  for row in AUDIENCES: conn.execute('INSERT INTO source.audiences(audience_name,age_group,gender,location,interest_category) VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING',row)
  audience_ids=[r[0] for r in conn.execute('SELECT audience_id FROM source.audiences ORDER BY audience_id LIMIT 6').fetchall()]
  ads=[r[0] for r in conn.execute('SELECT ad_id FROM source.ads ORDER BY ad_id').fetchall()]
  for d in (date(2026,11,9),date(2026,11,10)):
   for ad in ads:
    for aud in audience_ids:
     imp=500+ad*70+aud*35+d.day; clk=max(1,imp//20); spend=round(clk*(2+aud*.1),2); conv=clk//12
     conn.execute('INSERT INTO source.ad_audience_performance(ad_id,audience_id,report_date,impressions,clicks,spend,conversions,source_updated_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(ad_id,audience_id,report_date) DO UPDATE SET impressions=EXCLUDED.impressions,clicks=EXCLUDED.clicks,spend=EXCLUDED.spend,conversions=EXCLUDED.conversions,source_updated_at=EXCLUDED.source_updated_at,updated_at=CURRENT_TIMESTAMP',(ad,aud,d,imp,clk,spend,conv,now))
 print(f'audiences={len(audience_ids)} ads={len(ads)} audience_fact_rows={len(ads)*len(audience_ids)*2}')
if __name__=='__main__': main()
