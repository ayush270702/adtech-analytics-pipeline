import os
import psycopg
from psycopg.rows import dict_row
from datetime import date
from fastapi import FastAPI, HTTPException, Query
app=FastAPI(title='Media Ads Source API',version='1.0.0')
def db():
 return psycopg.connect(dbname=os.getenv('POSTGRES_DB','media_ads'),user=os.getenv('POSTGRES_USER','ads_admin'),password=os.environ['POSTGRES_PASSWORD'],host=os.getenv('POSTGRES_HOST','localhost'),port=int(os.getenv('POSTGRES_PORT','5432')),row_factory=dict_row)
@app.get('/health')
def health():
 try:
  with db() as c:c.execute('SELECT 1')
  return {'status':'ok','database':'connected'}
 except Exception as e:raise HTTPException(503,'database unavailable') from e
@app.get('/api/v1/ads')
def ads(page:int=Query(1,ge=1),page_size:int=Query(100,ge=1,le=1000)):
 q='SELECT a.ad_id,a.campaign_id,a.ad_name,a.creative_type,a.placement,a.ad_status,c.campaign_name,p.platform_name FROM source.ads a JOIN source.campaigns c USING(campaign_id) JOIN source.platforms p USING(platform_id) ORDER BY a.ad_id LIMIT %s OFFSET %s'
 with db() as c:
  data=c.execute(q,(page_size,(page-1)*page_size)).fetchall(); total=c.execute('SELECT COUNT(*) AS n FROM source.ads').fetchone()['n']
 return {'data':data,'page':page,'page_size':page_size,'total':total}
@app.get('/api/v1/ad-performance')
def performance(start_date:date|None=None,end_date:date|None=None,page:int=Query(1,ge=1),page_size:int=Query(500,ge=1,le=2000)):
 if start_date and end_date and end_date<start_date:raise HTTPException(400,'end_date must not precede start_date')
 clauses=[];params=[]
 if start_date:clauses.append('report_date >= %s');params.append(start_date)
 if end_date:clauses.append('report_date <= %s');params.append(end_date)
 where=(' WHERE '+' AND '.join(clauses)) if clauses else ''
 with db() as c:
  data=c.execute('SELECT * FROM source.ad_daily_performance'+where+' ORDER BY report_date,ad_id LIMIT %s OFFSET %s',(*params,page_size,(page-1)*page_size)).fetchall();total=c.execute('SELECT COUNT(*) AS n FROM source.ad_daily_performance'+where,params).fetchone()['n']
 return {'data':data,'page':page,'page_size':page_size,'total':total}
