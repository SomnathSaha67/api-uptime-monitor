"""Show the saved results through an API."""

from contextlib import closing
from fastapi import FASTAPI, HTTPException, Query
from pydantic import BaseModel

import database
from monitor import URLS

app = FastAPI(title="API Uptime Monitor")


class Summary(BaseModel):
  url: str
  checks: int
  uptime_percent: float
  avg_ms: float | None    # None if it never succeeded
  slowest_ms: float | None


def connect():
  return closing(database.open_db(database.DB))


@app.get("/summary", response_model=list[Summary])
def summary():
  with connect() as db:
    return database.summary(db)
  

@app.get("/history")
def history(url: str, limit: int = Query(20, ge=1, le=500)):
  if url not in URLS:
    raise HTTPException(404, "This address is not monitored")
  with connect() as db:
    return database.history(db, url, limit)
  

@app.get("/alerts")
def alerts():
  with connect() as db:
    return database.alerts(db)