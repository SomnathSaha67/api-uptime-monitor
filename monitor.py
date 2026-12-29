"""Check every address once a minute."""

import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor

import database
from alerts import alert_if_needed
from checker import check

URLS = [
  "https://pypi.org/pypi/requests/json",
  "https://en.wikipedia.org/api/rest_v1/page/summary/Python_(programming_language)",
  "https://api.open-meteo.com/v1/forecast?latitude=22.57&longitude=88.36&current=temperature_2m",
  "http://localhost:9999",    # fails on purpose to test alerts
  "https://github.com",
  "https://www.google.com",
  "https://www.wikipedia.org"
]
INTERVAL = 60    # seconds
LOCATION = os.environ.get("LOCATION", "laptop")


def run_round(db, urls=URLS):
  # Visit all addresses at the same time, so a slow one does not delay others
  with ThreadPoolExecutor(max_workers=len(urls)) as pool:
    results = list(pool.map(check, urls))
  # Save in the main thread: a SQLite connection stays in one thread
  for url, result in zip(urls, results):
    database.save_check(db, url, location=LOCATION, **result)
    if not result["ok"]:
      logging.info("FAILED %s (%s)", url, result["error"])
      alert_if_needed(db, url)
  good = sum(r["ok"] for r in results)
  logging.info("Round done: %d good, %d bad", good, len(results) - good)


def main():
  logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("monitor.log")])
  db = database.open_db()
  logging.info("Monitoring %d addresses. Press Ctrl+C to stop.", len(URLS))
  try:
    while True:
      start = time.monotonic()
      try:
        run_round(db)
      except Exception:    # record the problem and keep monitoring
        logging.exception("Round failed")
      time.sleep(max(0, INTERVAL - (time.monotonic() - start)))
  except KeyboardInterrupt:
    logging.info("Stopped.")
  finally:
    db.close()


if __name__ == "__main__":
  main()