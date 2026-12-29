"""Raise one alert when an address keeps failing."""

import logging

import database

THRESHOLD = 3


def alert_if_needed(db, url):
  # Exactly 3: the 4th, 5th... failure statys quiet, so no repeats.
  # A success resets the count, so a new outage alerts again.
  if database.failures_in_a_row(db, url) != THRESHOLD:
    return False
  message = f"{url} failed {THRESHOLD} checks in a row"
  database.save_alert(db, url, message)
  logging.warning("ALERT: %s", message)
  return True