"""Retrying, paginated REST extraction to immutable Bronze JSON batches."""
import json, os, time, uuid
from datetime import datetime, timezone
from pathlib import Path
import requests
from dotenv import load_dotenv
load_dotenv()
BASE = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")
ROOT = Path(os.getenv("DATA_LAKE_PATH", "./data")) / "bronze"
DATASETS = {"clients":"/api/v1/clients","platforms":"/api/v1/platforms","campaigns":"/api/v1/campaigns",
            "ads":"/api/v1/ads","audiences":"/api/v1/audiences","ad_daily_performance":"/api/v1/ad-performance",
            "ad_audience_performance":"/api/v1/ad-audience-performance","campaign_daily_budget":"/api/v1/campaign-budget"}

def request_page(session, url, params, attempts=4):
    for attempt in range(attempts):
        try:
            response = session.get(url, params=params, timeout=(5, 45))
            response.raise_for_status()
            return response.json()
        except requests.RequestException:
            if attempt == attempts - 1:
                raise
            time.sleep(min(2 ** attempt, 10))

def extract_dataset(session, name, endpoint, start_date=None, end_date=None, page_size=500):
    run_id = uuid.uuid4().hex
    stamp = datetime.now(timezone.utc)
    out = ROOT / name / f"ingest_date={stamp:%Y-%m-%d}" / f"run_id={run_id}"
    out.mkdir(parents=True, exist_ok=True)
    page, count = 1, 0
    while True:
        params = {"page": page, "page_size": page_size}
        if start_date: params["start_date"] = start_date
        if end_date: params["end_date"] = end_date
        payload = request_page(session, BASE + endpoint, params)
        (out / f"part-{page:05d}.json").write_text(json.dumps(payload, default=str), encoding="utf-8")
        rows = payload.get("data", [])
        count += len(rows)
        if not rows or page * page_size >= payload.get("total", 0): break
        page += 1
    manifest = {"dataset":name,"run_id":run_id,"extracted_at":stamp.isoformat(),"record_count":count,"pages":page}
    (out / "_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"{name}: {count} rows -> {out}")
    return count

def main():
    session = requests.Session()
    session.headers.update({"Accept":"application/json","User-Agent":"media-ads-pipeline/1.0"})
    start = os.getenv("EXTRACT_START_DATE")
    end = os.getenv("EXTRACT_END_DATE")
    total = sum(extract_dataset(session,n,p,start,end) for n,p in DATASETS.items())
    print(f"Extraction complete: {total} records across {len(DATASETS)} datasets.")

if __name__ == "__main__":
    main()
