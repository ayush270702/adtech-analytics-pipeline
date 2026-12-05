import os,json
from datetime import datetime,timezone
from pathlib import Path
import psycopg
from dotenv import load_dotenv
load_dotenv()
DSN=dict(dbname=os.getenv("POSTGRES_DB","media_ads"),user=os.getenv("POSTGRES_USER","ads_admin"),password=os.environ["POSTGRES_PASSWORD"],host=os.getenv("POSTGRES_HOST","localhost"),port=int(os.getenv("POSTGRES_PORT","5432")))
CHECKS=[("ad_daily_performance","source.ad_daily_performance","silver.ad_daily_performance"),("ad_audience_performance","source.ad_audience_performance","silver.ad_audience_performance"),("campaign_daily_budget","source.campaign_daily_budget","silver.campaign_daily_budget")]
def main():
 results=[]
 with psycopg.connect(**DSN) as conn:
  for name,src,sil in CHECKS:
   a=conn.execute(f"SELECT COUNT(*) FROM {src}").fetchone()[0];b=conn.execute(f"SELECT COUNT(*) FROM {sil}").fetchone()[0]
   results.append({"dataset":name,"source_count":a,"silver_count":b,"passed":a==b})
 out=Path(os.getenv("DATA_LAKE_PATH","./data"))/"quality";out.mkdir(parents=True,exist_ok=True)
 (out/"latest_reconciliation.json").write_text(json.dumps({"checked_at":datetime.now(timezone.utc).isoformat(),"results":results},indent=2))
 for r in results: print(r)
 if not all(x["passed"] for x in results): raise SystemExit("Reconciliation failed")
if __name__=="__main__":main()
