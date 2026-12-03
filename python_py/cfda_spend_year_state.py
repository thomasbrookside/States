import csv
import json
import shutil
import time
from datetime import date
from pathlib import Path

import requests


SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "data_results"
DATA_FILE = DATA_DIR / "cfda_spend_year_state.csv"
TEMP_FILE = DATA_FILE.with_suffix(".csv.tmp")
PARAMS_FILE = SCRIPT_DIR / "params.json"
CHECKPOINT_DIR = DATA_DIR / ".cfda_spend_year_state_checkpoint"
MANIFEST_FILE = CHECKPOINT_DIR / "manifest.json"
API_URL = "https://api.usaspending.gov/api/v2/search/spending_by_category/cfda/"
MAX_ATTEMPTS = 5
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}

STATES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI",
    "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI",
    "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC",
    "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT",
    "VT", "VA", "WA", "WV", "WI", "WY", "DC", "GU", "MH", "MP", "PR",
    "VI",
]

with PARAMS_FILE.open("r", encoding="utf-8") as params_file:
    start_date = json.load(params_file)["startdate"]

if not DATA_DIR.is_dir():
    raise SystemExit(f"Required data directory does not exist: {DATA_DIR}")

CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
if MANIFEST_FILE.exists():
    with MANIFEST_FILE.open("r", encoding="utf-8") as manifest_file:
        manifest = json.load(manifest_file)
    if manifest.get("start_date") != start_date or manifest.get("states") != STATES:
        raise SystemExit(
            "Saved state-year progress uses different parameters. "
            f"Remove {CHECKPOINT_DIR} to discard it and start a fresh run."
        )
    years = manifest["years"]
else:
    first_year = int(start_date[:4])
    current_year = date.today().year
    years = list(range(first_year, current_year))
    manifest = {"start_date": start_date, "years": years, "states": STATES}
    manifest_temp = CHECKPOINT_DIR / "manifest.json.tmp"
    with manifest_temp.open("w", encoding="utf-8") as manifest_file:
        json.dump(manifest, manifest_file, indent=2)
    manifest_temp.replace(MANIFEST_FILE)

total_pairs = len(STATES) * len(years)
completed_pairs = sum(
    1
    for state in STATES
    for year in years
    if (CHECKPOINT_DIR / f"{year}_{state}.csv").exists()
)
print(
    f"Refreshing state-year spending for {len(years)} years "
    f"({years[0] if years else 'no years'} through {years[-1] if years else 'no years'}); "
    f"resuming with {completed_pairs} of {total_pairs} state-year queries complete."
)

skipped_missing_code = 0

try:
    with requests.Session() as session:
        for state in STATES:
            for year in years:
                pair_file = CHECKPOINT_DIR / f"{year}_{state}.csv"
                if pair_file.exists():
                    continue

                pair_temp = CHECKPOINT_DIR / f".{year}_{state}.csv.tmp"
                try:
                    with pair_temp.open("w", newline="", encoding="utf-8") as output_file:
                        writer = csv.writer(output_file)
                        page = 1

                        while True:
                            payload = {
                                "filters": {
                                    "recipient_locations": [
                                        {"country": "USA", "state": state}
                                    ],
                                    "award_type_codes": [
                                        "02", "03", "04", "05", "06", "10", "11"
                                    ],
                                    "time_period": [
                                        {
                                            "start_date": f"{year}-01-01",
                                            "end_date": f"{year}-12-31",
                                        }
                                    ],
                                },
                                "category": "cfda",
                                "limit": 100,
                                "subawards": False,
                                "page": page,
                            }

                            for attempt in range(1, MAX_ATTEMPTS + 1):
                                try:
                                    response = session.post(
                                        API_URL, json=payload, timeout=60
                                    )
                                    response.raise_for_status()
                                    result_page = response.json()
                                    break
                                except (requests.RequestException, ValueError) as error:
                                    error_response = getattr(error, "response", None)
                                    status_code = getattr(
                                        error_response, "status_code", None
                                    )
                                    retryable = (
                                        status_code is None
                                        or status_code in RETRYABLE_STATUS_CODES
                                    )
                                    if not retryable or attempt == MAX_ATTEMPTS:
                                        raise RuntimeError(
                                            f"USAspending request failed for {state}, "
                                            f"{year}, page {page} after {attempt} "
                                            f"attempt(s): {error}"
                                        ) from error

                                    delay = 2 ** attempt
                                    print(
                                        f"Temporary API error for {state}, {year}, "
                                        f"page {page}; retrying in {delay} seconds "
                                        f"(attempt {attempt + 1} of {MAX_ATTEMPTS})."
                                    )
                                    time.sleep(delay)

                            if not isinstance(result_page, dict):
                                raise RuntimeError(
                                    f"Unexpected API response for {state}, {year}, "
                                    f"page {page}: expected an object."
                                )

                            results = result_page.get("results")
                            metadata = result_page.get("page_metadata")
                            if not isinstance(results, list) or not isinstance(metadata, dict):
                                raise RuntimeError(
                                    f"Unexpected API response for {state}, {year}, "
                                    f"page {page}: missing results or page metadata."
                                )

                            for result in results:
                                if not isinstance(result, dict):
                                    raise RuntimeError(
                                        f"Unexpected result format for {state}, "
                                        f"{year}, page {page}."
                                    )

                                code = result.get("code")
                                if not code:
                                    skipped_missing_code += 1
                                    continue

                                writer.writerow(
                                    [code, state, result.get("amount"), year]
                                )

                            output_file.flush()
                            has_next = metadata.get("hasNext")
                            if not isinstance(has_next, bool):
                                raise RuntimeError(
                                    f"Unexpected pagination metadata for {state}, "
                                    f"{year}, page {page}."
                                )
                            if not has_next:
                                break
                            page += 1

                    pair_temp.replace(pair_file)
                    completed_pairs += 1
                    print(
                        f"Saved {state} {year} "
                        f"({completed_pairs}/{total_pairs} queries complete)."
                    )
                except Exception:
                    pair_temp.unlink(missing_ok=True)
                    raise

    with TEMP_FILE.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["Code", "State", "Amount", "Year"])
        for state in STATES:
            for year in years:
                pair_file = CHECKPOINT_DIR / f"{year}_{state}.csv"
                with pair_file.open("r", newline="", encoding="utf-8") as pair_data:
                    writer.writerows(csv.reader(pair_data))

    TEMP_FILE.replace(DATA_FILE)
except Exception as error:
    TEMP_FILE.unlink(missing_ok=True)
    raise SystemExit(
        f"Refresh stopped: {error}\n"
        f"Completed state-year results are saved in {CHECKPOINT_DIR} and will be "
        f"reused when you rerun the script. The existing {DATA_FILE.name} was left unchanged."
    ) from error

shutil.rmtree(CHECKPOINT_DIR, ignore_errors=True)
print(f"Saved refreshed state-year spending data to {DATA_FILE}.")
if skipped_missing_code:
    print(f"Skipped {skipped_missing_code} results with no CFDA code in this run.")
