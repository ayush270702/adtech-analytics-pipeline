import os,psycopg
from dotenv import load_dotenv
load_dotenv()
DSN=dict(dbname=os.getenv("POSTGRES_DB","media_ads"),user=os.getenv("POSTGRES_USER","ads_admin"),password=os.environ["POSTGRES_PASSWORD"],host=os.getenv("POSTGRES_HOST","localhost"),port=int(os.getenv("POSTGRES_PORT","5432")))
def main():
 with psycopg.connect(**DSN) as conn:
  conn.execute("""CREATE TABLE IF NOT EXISTS analytics.advertising_anomalies(anomaly_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,report_date DATE NOT NULL,campaign_id BIGINT NOT NULL,anomaly_type VARCHAR(80) NOT NULL,observed_value NUMERIC(16,2) NOT NULL,baseline_value NUMERIC(16,2) NOT NULL,deviation_percentage NUMERIC(10,2) NOT NULL,severity VARCHAR(20) NOT NULL,detected_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,status VARCHAR(20) NOT NULL DEFAULT 'OPEN',UNIQUE(report_date,campaign_id,anomaly_type))""")
  rows=conn.execute("""WITH daily AS (SELECT c.campaign_id,p.report_date,SUM(p.spend) spend FROM source.ad_daily_performance p JOIN source.ads a USING(ad_id) JOIN source.campaigns c USING(campaign_id) GROUP BY c.campaign_id,p.report_date),scored AS (SELECT *,AVG(spend) OVER(PARTITION BY campaign_id ORDER BY report_date ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING) baseline,COUNT(*) OVER(PARTITION BY campaign_id ORDER BY report_date ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING) history FROM daily) SELECT report_date,campaign_id,spend,baseline,ROUND(((spend-baseline)/NULLIF(baseline,0))*100,2) deviation FROM scored WHERE history>=3 AND baseline>0 AND spend>baseline*1.5""").fetchall()
  for d,c,o,b,v in rows:
   conn.execute("""INSERT INTO analytics.advertising_anomalies(report_date,campaign_id,anomaly_type,observed_value,baseline_value,deviation_percentage,severity) VALUES(%s,%s,'SPEND_SPIKE',%s,%s,%s,%s) ON CONFLICT(report_date,campaign_id,anomaly_type) DO UPDATE SET observed_value=EXCLUDED.observed_value,baseline_value=EXCLUDED.baseline_value,deviation_percentage=EXCLUDED.deviation_percentage,severity=EXCLUDED.severity,detected_at=CURRENT_TIMESTAMP""",(d,c,o,b,v,"HIGH" if v>=100 else "MEDIUM"))
  print(f"Detected/upserted {len(rows)} spend anomaly candidates")
if __name__=="__main__":main()
