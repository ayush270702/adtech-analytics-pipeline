import json,os
from datetime import datetime,timezone
from pathlib import Path
import requests
from dotenv import load_dotenv
load_dotenv();BASE=os.getenv('API_BASE_URL','http://localhost:8000');ROOT=Path(os.getenv('DATA_LAKE_PATH','./data'))/'bronze'
def extract(endpoint,dataset,page_size=500):
 run=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');out=ROOT/dataset/f'ingest_date={run[:8]}'/f'run_id={run}';out.mkdir(parents=True,exist_ok=True);page=1;total=0
 while True:
  r=requests.get(BASE+endpoint,params={'page':page,'page_size':page_size},timeout=30);r.raise_for_status();payload=r.json();(out/f'part-{page:05d}.json').write_text(json.dumps(payload,default=str,indent=2),encoding='utf-8');n=len(payload.get('data',[]));total+=n
  if not n or page*page_size>=payload.get('total',0):break
  page+=1
 print(f'{dataset}: {total} records, {page} page(s), {out}')
if __name__=='__main__':extract('/api/v1/ads','ads');extract('/api/v1/ad-performance','ad_daily_performance')
