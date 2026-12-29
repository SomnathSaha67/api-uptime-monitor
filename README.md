# api-uptime-monitor

Checks a list of websites and APIs every minute, records whether each one answered and how fast, and raises one alert after 3 failures in a row.

## How it works

```mermaid
flowchart LR
    M[monitor.py<br>every 60 s] --> C[checker.py<br>up to 3 tries]
    C --> W[(websites)]
    M --> D[(SQLite<br>uptime.db)]
    M --> A[alerts.py] --> D
    D --> P[api.py<br>FastAPI]
```

## Run it (Windows PowerShell)

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    pytest -q
    python monitor.py

In a second terminal (activate `.venv` again):

    uvicorn api:app

Open http://127.0.0.1:8000/docs

| Endpoint | Returns |
|---|---|
| `GET /summary` | checks, uptime %, average and slowest response per address |
| `GET /history?url=...&limit=20` | latest checks for one address (limit 1 to 500) |
| `GET /alerts` | all alerts |

To label where the monitor runs: `$env:LOCATION="home"` before starting it.

## Design choices

- SQLite: one file, no server; enough for one writer.
- Addresses are checked at the same time, so a slow one does not delay the rest.
- The failure count is read from the database, so it survives restarts.
- `localhost:9999` is included to fail on purpose and prove alerts work. Do not count it as a real outage.

## Measured results

A short first run from one laptop on 29 Dec 2026, from the `/summary` endpoint:

| Address | Checks | Uptime | Average (ms) | Slowest (ms) |
|---|---|---|---|---|
| pypi.org (requests JSON) | 38 | 100% | 1912 | 5674 |
| en.wikipedia.org (summary API) | 38 | 100% | 2001 | 6065 |
| api.open-meteo.com (forecast) | 23 | 100% | 1826 | 3214 |
| github.com | 38 | 100% | 2257 | 8071 |
| www.google.com | 38 | 100% | 2049 | 5451 |
| www.wikipedia.org | 38 | 100% | 2075 | 5959 |
| localhost:9999 (fails on purpose) | 38 | 0% | - | - |

- 213 checks of the 6 real services, all successful.
- Not in the table: 15 failed checks of a mistyped Open-Meteo address, recorded before it was fixed.
- `pytest -q`: 5 passed, 1 warning.

## Limits

- The results above cover a short run, too short to judge any service's reliability.
- A check that succeeds on a retry counts as up.
- Response times depend on my laptop and internet connection.
- Runs on one laptop, so a problem with my own internet looks like every site is down.
- Nothing is checked while the laptop is off or asleep.
- Alerts appear only in the terminal, log and API; no email or phone message.
- No recovery alert when a site comes back.
- A site that blocks automated visits is counted as down.
- The database grows without cleanup.