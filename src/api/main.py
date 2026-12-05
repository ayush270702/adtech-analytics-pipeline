"""Read-only REST API exposing the synthetic advertising source system."""
import os
from datetime import date
from fastapi import FastAPI, HTTPException, Query
from psycopg import connect, sql
from psycopg.rows import dict_row

app = FastAPI(title="Media Ads Source API", version="1.1.0", description="Paginated synthetic advertising reporting API")

def get_conn():
    return connect(
        dbname=os.getenv("POSTGRES_DB", "media_ads"),
        user=os.getenv("POSTGRES_USER", "ads_admin"),
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        row_factory=dict_row,
    )

@app.get("/health")
def health():
    try:
        with get_conn() as conn:
            conn.execute("SELECT 1")
        return {"status": "ok", "database": "connected"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="database unavailable") from exc

def page_query(query: str, params: tuple, page: int, page_size: int, count_query: str, count_params: tuple = ()):
    with get_conn() as conn:
        rows = conn.execute(query, (*params, page_size, (page - 1) * page_size)).fetchall()
        total = conn.execute(count_query, count_params).fetchone()["n"]
    return {"data": rows, "page": page, "page_size": page_size, "total": total}

@app.get("/api/v1/clients")
def clients(page: int = Query(1, ge=1), page_size: int = Query(500, ge=1, le=2000)):
    q = "SELECT * FROM source.clients ORDER BY client_id LIMIT %s OFFSET %s"
    return page_query(q, (), page, page_size, "SELECT COUNT(*) n FROM source.clients")

@app.get("/api/v1/platforms")
def platforms(page: int = Query(1, ge=1), page_size: int = Query(500, ge=1, le=2000)):
    q = "SELECT * FROM source.platforms ORDER BY platform_id LIMIT %s OFFSET %s"
    return page_query(q, (), page, page_size, "SELECT COUNT(*) n FROM source.platforms")

@app.get("/api/v1/campaigns")
def campaigns(page: int = Query(1, ge=1), page_size: int = Query(500, ge=1, le=2000)):
    q = """SELECT c.*, cl.client_name, p.platform_name FROM source.campaigns c
           JOIN source.clients cl USING(client_id) JOIN source.platforms p USING(platform_id)
           ORDER BY c.campaign_id LIMIT %s OFFSET %s"""
    return page_query(q, (), page, page_size, "SELECT COUNT(*) n FROM source.campaigns")

@app.get("/api/v1/ads")
def ads(page: int = Query(1, ge=1), page_size: int = Query(500, ge=1, le=2000)):
    q = """SELECT a.*, c.campaign_name, cl.client_name, p.platform_name
           FROM source.ads a JOIN source.campaigns c USING(campaign_id)
           JOIN source.clients cl USING(client_id) JOIN source.platforms p USING(platform_id)
           ORDER BY a.ad_id LIMIT %s OFFSET %s"""
    return page_query(q, (), page, page_size, "SELECT COUNT(*) n FROM source.ads")

@app.get("/api/v1/audiences")
def audiences(page: int = Query(1, ge=1), page_size: int = Query(500, ge=1, le=2000)):
    q = "SELECT * FROM source.audiences ORDER BY audience_id LIMIT %s OFFSET %s"
    return page_query(q, (), page, page_size, "SELECT COUNT(*) n FROM source.audiences")

def performance_endpoint(table: str, order: str, start_date: date | None, end_date: date | None, page: int, page_size: int):
    if start_date and end_date and end_date < start_date:
        raise HTTPException(400, "end_date must not precede start_date")
    where, params = [], []
    if start_date:
        where.append("report_date >= %s"); params.append(start_date)
    if end_date:
        where.append("report_date <= %s"); params.append(end_date)
    clause = (" WHERE " + " AND ".join(where)) if where else ""
    q = f"SELECT * FROM source.{table}{clause} ORDER BY {order} LIMIT %s OFFSET %s"
    count = f"SELECT COUNT(*) n FROM source.{table}{clause}"
    return page_query(q, tuple(params), page, page_size, count, tuple(params))

@app.get("/api/v1/ad-performance")
def ad_performance(start_date: date | None = None, end_date: date | None = None,
                   page: int = Query(1, ge=1), page_size: int = Query(500, ge=1, le=2000)):
    return performance_endpoint("ad_daily_performance", "report_date, ad_id", start_date, end_date, page, page_size)

@app.get("/api/v1/ad-audience-performance")
def ad_audience_performance(start_date: date | None = None, end_date: date | None = None,
                            page: int = Query(1, ge=1), page_size: int = Query(500, ge=1, le=2000)):
    return performance_endpoint("ad_audience_performance", "report_date, ad_id, audience_id", start_date, end_date, page, page_size)

@app.get("/api/v1/campaign-budget")
def campaign_budget(start_date: date | None = None, end_date: date | None = None,
                    page: int = Query(1, ge=1), page_size: int = Query(500, ge=1, le=2000)):
    return performance_endpoint("campaign_daily_budget", "report_date, campaign_id", start_date, end_date, page, page_size)
