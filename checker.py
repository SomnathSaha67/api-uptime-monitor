"""Visit one web address, retrying if it fails."""

import time
import requests

HEADERS = {"User-Agent": "api-uptime-monitor/1.0 (student project; "
           "https://github.com/SomnathSaha67)"}


def check(url, attempts=3, timeout=10, wait=2):
  """Return the result of up to 'attempts' visits."""
  status, error = None, None
  for attempt in range(1, attempts + 1):
    start = time.perf_counter()
    try:
      reply = requests.get(url, headers=HEADERS, timeout=timeout)
      status = reply.status_code
      if status < 400:    # 400 and above mean something went wrong
        ms = round((time.perf_counter() - start) * 1000, 1)
        return {"ok": True, "status_code": status,
                "response_ms": ms, "error": None}
      error = f"HTTP {status}"
    except requests.RequestException as problem:
      status, error = None, type(problem).__name__
    if attempt < attempts:
      time.sleep(wait)
  return {"ok": False, "status_code": status, "response_ms": None, "error": error}