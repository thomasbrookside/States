"""Download annual CFDA spending totals for each U.S. county.

Run from any working directory with:
    python python_py/cfda_by_county_year_spend.py

The output can be filtered by the five-digit county FIPS ID, CFDA code, and
calendar year to draw the county-level annual spending chart. Progress is
checkpointed so an interrupted run can resume. To start over with different
parameters, remove both the output CSV and the checkpoint CSV.
"""

import csv
import json
import time
from datetime import date
from pathlib import Path

import requests


SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "data_results"
PARAMS_FILE = SCRIPT_DIR / "params.json"

stateFile = DATA_DIR / "FIPS_State_Codes.csv"
countyFile = DATA_DIR / "FIPS_County_Codes.csv"
destFile = DATA_DIR / "cfda_by_county_year_spend.csv"
errorFile = DATA_DIR / "cfda_by_county_year_spend_errors.csv"
checkpointFile = DATA_DIR / ".cfda_by_county_year_spend_checkpoint.csv"

API_URL = "https://api.usaspending.gov/api/v2/search/spending_by_category/cfda/"
AWARD_TYPE_CODES = ["02", "03", "04", "05", "06", "10", "11"]
PAGE_SIZE = 100
MAX_ATTEMPTS = 5
MAX_CONSECUTIVE_TASK_FAILURES = 10
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


def load_counties():
    """Return unique (state abbreviation, county FIPS, full county FIPS) rows."""
    state_fips = {}
    with stateFile.open("r", newline="", encoding="utf-8-sig") as source:
        for row in csv.DictReader(source):
            state_fips[row["State"].strip()] = row["FIPS Code"].strip().zfill(2)

    counties = set()
    with countyFile.open("r", newline="", encoding="utf-8-sig") as source:
        for row in csv.DictReader(source):
            state = row["State"].strip()
            county = row["County"].strip().zfill(3)
            if state in state_fips:
                full_fips = state_fips[state] + county
                counties.add((state, county, full_fips))

    return sorted(counties)


def load_checkpoint():
    completed = set()
    if checkpointFile.exists():
        with checkpointFile.open("r", newline="", encoding="utf-8-sig") as source:
            for row in csv.DictReader(source):
                completed.add((row["State"], row["County"], int(row["Year"])))
    return completed


def post_page(session, payload):
    """Post one API page, retrying transient network and server failures."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = session.post(API_URL, json=payload, timeout=60)
            if response.status_code in RETRYABLE_STATUS_CODES:
                if attempt == MAX_ATTEMPTS:
                    response.raise_for_status()
                retry_after = response.headers.get("Retry-After")
                try:
                    delay = min(float(retry_after), 120) if retry_after else 2 ** (attempt - 1)
                except ValueError:
                    delay = 2 ** (attempt - 1)
                time.sleep(delay)
                continue

            response.raise_for_status()
            body = response.json()
            if not isinstance(body.get("results"), list) or "page_metadata" not in body:
                raise ValueError("USAspending returned an unexpected response format")
            return body
        except requests.exceptions.HTTPError as error:
            response = error.response
            if response is not None and response.status_code not in RETRYABLE_STATUS_CODES:
                raise
            if attempt == MAX_ATTEMPTS:
                raise
            time.sleep(2 ** (attempt - 1))
        except (requests.exceptions.RequestException, ValueError):
            if attempt == MAX_ATTEMPTS:
                raise
            time.sleep(2 ** (attempt - 1))


def query_county_year(session, state, county, county_id, year, start_date, end_date):
    """Fetch all CFDA totals for one county and calendar year."""
    results = []
    page = 1

    while True:
        payload = {
            "filters": {
                "recipient_locations": [
                    {"country": "USA", "state": state, "county": county}
                ],
                "award_type_codes": AWARD_TYPE_CODES,
                "time_period": [{"start_date": start_date, "end_date": end_date}],
            },
            "category": "cfda",
            "limit": PAGE_SIZE,
            "page": page,
            "subawards": False,
        }
        body = post_page(session, payload)

        for item in body["results"]:
            code = item.get("code")
            if code is not None:
                results.append({
                    "id": county_id,
                    "Code": str(code),
                    "State": state,
                    "County": county,
                    "Year": year,
                    "Amount": item.get("amount", 0),
                })

        if not body["page_metadata"].get("hasNext", False):
            return results
        page += 1


def main():
    with PARAMS_FILE.open("r", encoding="utf-8") as source:
        start_date = json.load(source)["startdate"]

    first_year = date.fromisoformat(start_date).year
    today = date.today()
    last_year = today.year
    if first_year > last_year:
        raise ValueError("params.json startdate cannot be in the future")

    counties = load_counties()

    if destFile.exists() and not checkpointFile.exists():
        raise FileExistsError(
            f"{destFile} exists without its checkpoint. Move or remove the old output "
            "before starting a fresh download."
        )

    output_fields = ["id", "Code", "State", "County", "Year", "Amount"]
    checkpoint_fields = ["State", "County", "Year"]
    if not destFile.exists():
        with destFile.open("w", newline="", encoding="utf-8") as output:
            csv.DictWriter(output, fieldnames=output_fields).writeheader()

    if not checkpointFile.exists():
        with checkpointFile.open("w", newline="", encoding="utf-8") as checkpoint:
            csv.DictWriter(checkpoint, fieldnames=checkpoint_fields).writeheader()

    with errorFile.open("w", newline="", encoding="utf-8") as errors:
        error_writer = csv.writer(errors)
        error_writer.writerow(["State", "County", "Year", "Error"])

    completed = load_checkpoint()
    total_tasks = len(counties) * (last_year - first_year + 1)
    county_keys = {(state, county) for state, county, _ in counties}
    finished_tasks = sum(
        1 for state, county, year in completed
        if (state, county) in county_keys and first_year <= year <= last_year
    )
    failures_in_a_row = 0

    print(
        f"Downloading county CFDA totals for {first_year}-{last_year}; "
        f"{len(counties):,} counties and up to {total_tasks:,} county-year queries."
    )

    with requests.Session() as session, \
            destFile.open("a", newline="", encoding="utf-8") as output, \
            checkpointFile.open("a", newline="", encoding="utf-8") as checkpoint, \
            errorFile.open("a", newline="", encoding="utf-8") as errors:
        output_writer = csv.DictWriter(output, fieldnames=output_fields)
        checkpoint_writer = csv.DictWriter(checkpoint, fieldnames=checkpoint_fields)
        error_writer = csv.writer(errors)

        for state, county, county_id in counties:
            for year in range(first_year, last_year + 1):
                task = (state, county, year)
                if task in completed:
                    continue

                year_start = f"{year}-01-01"
                if year == first_year and start_date > year_start:
                    year_start = start_date
                year_end = today.isoformat() if year == last_year else f"{year}-12-31"

                try:
                    rows = query_county_year(
                        session, state, county, county_id, year, year_start, year_end
                    )
                    output_writer.writerows(rows)
                    output.flush()
                    checkpoint_writer.writerow({"State": state, "County": county, "Year": year})
                    checkpoint.flush()
                    completed.add(task)
                    failures_in_a_row = 0
                except Exception as error:
                    error_writer.writerow([state, county, year, str(error)])
                    errors.flush()
                    failures_in_a_row += 1
                    print(f"Failed {state}-{county} {year}: {error}")
                    if failures_in_a_row >= MAX_CONSECUTIVE_TASK_FAILURES:
                        raise RuntimeError(
                            "Too many consecutive county-year failures; the run stopped. "
                            f"Fix the issue and run again to resume from {checkpointFile}."
                        ) from error

                finished_tasks += 1
                if finished_tasks % 100 == 0:
                    print(f"Completed {finished_tasks:,} of {total_tasks:,} county-year queries.")

    print(f"County-year spending data written to {destFile}")


if __name__ == "__main__":
    main()
