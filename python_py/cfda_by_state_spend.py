import csv
import json
import shutil
import time
from datetime import date
from pathlib import Path

import requests


SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "data_results"
DATA_FILE = DATA_DIR / "cfda_by_state_spend.csv"
TEMP_FILE = DATA_FILE.with_suffix(".csv.tmp")
PARAMS_FILE = SCRIPT_DIR / "params.json"
CHECKPOINT_DIR = DATA_DIR / ".cfda_by_state_spend_checkpoint"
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

CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
if MANIFEST_FILE.exists():
    with MANIFEST_FILE.open("r", encoding="utf-8") as manifest_file:
        manifest = json.load(manifest_file)
    if manifest.get("start_date") != start_date or manifest.get("states") != STATES:
        raise SystemExit(
            "Saved state-spending progress uses different parameters. "
            f"Remove {CHECKPOINT_DIR} to discard it and start a fresh run."
        )
    end_date = manifest["end_date"]
else:
    end_date = date.today().isoformat()
    manifest = {"start_date": start_date, "end_date": end_date, "states": STATES}
    manifest_temp = CHECKPOINT_DIR / "manifest.json.tmp"
    with manifest_temp.open("w", encoding="utf-8") as manifest_file:
        json.dump(manifest, manifest_file, indent=2)
    manifest_temp.replace(MANIFEST_FILE)

completed_states = sum(
    1 for state in STATES if (CHECKPOINT_DIR / f"{state}.csv").exists()
)
print(
    f"Refreshing state spending from {start_date} through {end_date}; "
    f"resuming with {completed_states} of {len(STATES)} states already complete."
)

skipped_missing_code = 0

try:
    with requests.Session() as session:
        for state in STATES:
            state_file = CHECKPOINT_DIR / f"{state}.csv"
            if state_file.exists():
                continue

            state_temp = CHECKPOINT_DIR / f".{state}.csv.tmp"
            try:
                with state_temp.open("w", newline="", encoding="utf-8") as output_file:
                    writer = csv.writer(output_file)
                    page = 1

                    while True:
                        payload = {
                            "filters": {
                                "recipient_locations": [
                                    {"country": "USA", "state": state}
                                ],
                                "award_type_codes": ["02", "03", "04", "05", "06", "10", "11"],
                                "time_period": [
                                    {"start_date": start_date, "end_date": end_date}
                                ],
                            },
                            "category": "cfda",
                            "limit": 100,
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
                                status_code = getattr(error_response, "status_code", None)
                                retryable = (
                                    status_code is None
                                    or status_code in RETRYABLE_STATUS_CODES
                                )
                                if not retryable or attempt == MAX_ATTEMPTS:
                                    raise RuntimeError(
                                        f"USAspending request failed for {state}, page {page} "
                                        f"after {attempt} attempt(s): {error}"
                                    ) from error

                                delay = 2 ** attempt
                                print(
                                    f"Temporary API error for {state}, page {page}; "
                                    f"retrying in {delay} seconds "
                                    f"(attempt {attempt + 1} of {MAX_ATTEMPTS})."
                                )
                                time.sleep(delay)

                        if not isinstance(result_page, dict):
                            raise RuntimeError(
                                f"Unexpected API response for {state}, page {page}: "
                                "expected an object."
                            )

                        results = result_page.get("results")
                        metadata = result_page.get("page_metadata")
                        if not isinstance(results, list) or not isinstance(metadata, dict):
                            raise RuntimeError(
                                f"Unexpected API response for {state}, page {page}: "
                                "missing results or page metadata."
                            )

                        for result in results:
                            if not isinstance(result, dict):
                                raise RuntimeError(
                                    f"Unexpected result format for {state}, page {page}."
                                )

                            code = result.get("code")
                            if not code:
                                skipped_missing_code += 1
                                continue

                            writer.writerow([code, state, result.get("amount")])

                        output_file.flush()
                        has_next = metadata.get("hasNext")
                        if not isinstance(has_next, bool):
                            raise RuntimeError(
                                f"Unexpected pagination metadata for {state}, page {page}."
                            )
                        if not has_next:
                            break
                        page += 1

                state_temp.replace(state_file)
                completed_states += 1
                print(f"Saved {state} ({completed_states}/{len(STATES)} states complete).")
            except Exception:
                state_temp.unlink(missing_ok=True)
                raise

    with TEMP_FILE.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["Code", "State", "Amount"])
        for state in STATES:
            state_file = CHECKPOINT_DIR / f"{state}.csv"
            with state_file.open("r", newline="", encoding="utf-8") as state_data:
                writer.writerows(csv.reader(state_data))

    TEMP_FILE.replace(DATA_FILE)
except Exception as error:
    TEMP_FILE.unlink(missing_ok=True)
    raise SystemExit(
        f"Refresh stopped: {error}\n"
        f"Completed state results are saved in {CHECKPOINT_DIR} and will be reused "
        "when you rerun the script. The existing "
        f"{DATA_FILE.name} was left unchanged."
    ) from error

shutil.rmtree(CHECKPOINT_DIR, ignore_errors=True)
print(f"Saved refreshed state spending data to {DATA_FILE}.")
if skipped_missing_code:
    print(f"Skipped {skipped_missing_code} results with no CFDA code.")
