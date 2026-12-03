import csv
import hashlib
import json
import shutil
import sqlite3
import time
from datetime import date
from pathlib import Path

import requests


SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "data_results"
SPEND_FILE = DATA_DIR / "cfda_by_state_spend.csv"
DATA_FILE = DATA_DIR / "cfda_by_county_spend.csv"
TEMP_FILE = DATA_FILE.with_suffix(".csv.tmp")
ERROR_FILE = DATA_DIR / "cfda_by_county_spend_errors.csv"
PARAMS_FILE = SCRIPT_DIR / "params.json"
CHECKPOINT_DIR = DATA_DIR / ".cfda_by_county_spend_checkpoint"
CHECKPOINT_DB = CHECKPOINT_DIR / "progress.sqlite3"
API_URL = "https://api.usaspending.gov/api/v2/search/spending_by_category/county/"
MAX_ATTEMPTS = 5
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
OUTAGE_RETRY_DELAY_SECONDS = 60
MAX_OUTAGE_CYCLES_BEFORE_RESTART = 2
RESTART_EXIT_CODE = 75


class RestartFromCheckpoint(Exception):
    """Tell the launcher to restart this process from saved progress."""


def load_program_state_pairs(path):
    pairs = []
    seen = set()
    with path.open("r", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames:
            raise RuntimeError(f"No header row found in {path}.")
        for row in reader:
            normalized = {
                (key or "").strip(): (value or "").strip()
                for key, value in row.items()
            }
            code = normalized.get("Code")
            state = normalized.get("State")
            if not code or not state:
                continue
            pair = (code, state)
            if pair not in seen:
                seen.add(pair)
                pairs.append(pair)
    if not pairs:
        raise RuntimeError(f"No program/state pairs found in {path}.")
    return pairs


def configure_checkpoint(connection, start_date, requested_end_date, input_hash):
    connection.execute(
        "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS completed_queries (
            program_code TEXT NOT NULL,
            state TEXT NOT NULL,
            PRIMARY KEY (program_code, state)
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS county_spending (
            program_code TEXT NOT NULL,
            state TEXT NOT NULL,
            county_code TEXT NOT NULL,
            amount TEXT,
            PRIMARY KEY (program_code, state, county_code)
        )"""
    )

    settings = dict(connection.execute("SELECT key, value FROM settings"))
    if settings:
        if (
            settings.get("start_date") != start_date
            or settings.get("input_sha256") != input_hash
        ):
            raise RuntimeError(
                "Saved county-spending progress belongs to different inputs or dates. "
                f"Remove {CHECKPOINT_DIR} to discard it and start a fresh run."
            )
        return settings["end_date"]

    expected = {
        "start_date": start_date,
        "end_date": requested_end_date,
        "input_sha256": input_hash,
    }
    if not settings:
        connection.executemany(
            "INSERT INTO settings (key, value) VALUES (?, ?)", expected.items()
        )
        connection.commit()
    return requested_end_date


def request_page(session_holder, payload, program_code, state, page):
    outage_count = 0
    while True:
        succeeded = False
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                response = session_holder[0].post(API_URL, json=payload, timeout=60)
                response.raise_for_status()
                result_page = response.json()
                succeeded = True
                break
            except (requests.RequestException, ValueError) as error:
                error_response = getattr(error, "response", None)
                status_code = getattr(error_response, "status_code", None)
                retryable = (
                    not isinstance(error, requests.exceptions.SSLError)
                    and (status_code is None or status_code in RETRYABLE_STATUS_CODES)
                )
                if not retryable:
                    raise RuntimeError(
                        f"USAspending request failed for CFDA {program_code}, {state}, "
                        f"page {page}: {error}"
                    ) from error

                if attempt == MAX_ATTEMPTS:
                    outage_count += 1
                    # A newly created Session discards any stale keep-alive connection
                    # that may be repeatedly producing RemoteDisconnected errors.
                    session_holder[0].close()
                    session_holder[0] = requests.Session()
                    if outage_count >= MAX_OUTAGE_CYCLES_BEFORE_RESTART:
                        print(
                            f"CFDA {program_code}, {state}, page {page} failed "
                            f"after {outage_count} outage cycles. Last error: {error}. "
                            "Restarting from the saved checkpoint."
                        )
                        raise RestartFromCheckpoint(
                            f"CFDA {program_code}, {state}, page {page} kept "
                            f"failing for {outage_count} outage cycles."
                        )
                    print(
                        f"CFDA {program_code}, {state}, page {page} is still failing "
                        f"after {MAX_ATTEMPTS} attempts. Waiting "
                        f"{OUTAGE_RETRY_DELAY_SECONDS} seconds, then retrying this "
                        f"page (outage cycle {outage_count}). Last error: {error}. "
                        "Completed queries remain checkpointed."
                    )
                    time.sleep(OUTAGE_RETRY_DELAY_SECONDS)
                    break

                delay = 2 ** attempt
                print(
                    f"Temporary API error for CFDA {program_code}, {state}, page {page}; "
                    f"retrying in {delay} seconds (attempt {attempt + 1} of {MAX_ATTEMPTS})."
                )
                time.sleep(delay)
        else:
            continue

        if succeeded:
            break

    if not isinstance(result_page, dict):
        raise RuntimeError(
            f"Unexpected API response for CFDA {program_code}, {state}, page {page}."
        )
    results = result_page.get("results")
    metadata = result_page.get("page_metadata")
    if not isinstance(results, list) or not isinstance(metadata, dict):
        raise RuntimeError(
            f"API response is missing results or pagination metadata for CFDA "
            f"{program_code}, {state}, page {page}."
        )
    has_next = metadata.get("hasNext")
    if not isinstance(has_next, bool):
        raise RuntimeError(
            f"Invalid pagination metadata for CFDA {program_code}, {state}, page {page}."
        )
    return results, has_next


with PARAMS_FILE.open("r", encoding="utf-8") as params_file:
    start_date = json.load(params_file)["startdate"]
requested_end_date = date.today().isoformat()

if not SPEND_FILE.is_file():
    raise SystemExit(f"Required input file does not exist: {SPEND_FILE}")
if not DATA_DIR.is_dir():
    raise SystemExit(f"Required data directory does not exist: {DATA_DIR}")

try:
    program_state_pairs = load_program_state_pairs(SPEND_FILE)
except Exception as error:
    raise SystemExit(f"Unable to read state spending input: {error}") from error

input_hash = hashlib.sha256(SPEND_FILE.read_bytes()).hexdigest()
CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
connection = sqlite3.connect(CHECKPOINT_DB)
skipped_missing_county = 0

try:
    end_date = configure_checkpoint(
        connection, start_date, requested_end_date, input_hash
    )
    completed = {
        (code, state)
        for code, state in connection.execute(
            "SELECT program_code, state FROM completed_queries"
        )
    }
    total_queries = len(program_state_pairs)
    completed_count = len(completed)
    print(
        f"Refreshing county data for {total_queries} program/state queries; "
        f"resuming with {completed_count} already complete."
    )

    session_holder = [requests.Session()]
    try:
        for code, state in program_state_pairs:
            if (code, state) in completed:
                continue

            page = 1
            query_results = []
            while True:
                payload = {
                    "filters": {
                        "program_numbers": [code],
                        "award_type_codes": ["02", "03", "04", "05", "06", "10", "11"],
                        "recipient_locations": [{"country": "USA", "state": state}],
                        "time_period": [
                            {"start_date": start_date, "end_date": end_date}
                        ],
                    },
                    "category": "category",
                    "limit": 100,
                    "page": page,
                }

                results, has_next = request_page(
                    session_holder, payload, code, state, page
                )
                for result in results:
                    if not isinstance(result, dict):
                        raise RuntimeError(
                            f"Unexpected result format for CFDA {code}, {state}, page {page}."
                        )
                    county_code = result.get("code")
                    amount = result.get("amount")
                    if not county_code:
                        skipped_missing_county += 1
                        continue
                    query_results.append(
                        (code, state, str(county_code), "" if amount is None else str(amount))
                    )

                if not has_next:
                    break
                page += 1

            with connection:
                connection.executemany(
                    """INSERT OR REPLACE INTO county_spending
                       (program_code, state, county_code, amount)
                       VALUES (?, ?, ?, ?)""",
                    query_results,
                )
                connection.execute(
                    """INSERT OR REPLACE INTO completed_queries
                       (program_code, state) VALUES (?, ?)""",
                    (code, state),
                )

            completed_count += 1
            if completed_count % 100 == 0 or completed_count == total_queries:
                print(
                    f"Completed {completed_count}/{total_queries} program/state queries "
                    f"(latest: CFDA {code}, {state})."
                )
    finally:
        session_holder[0].close()

    with TEMP_FILE.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["Code", "State", "County", "Amount"])
        writer.writerows(
            connection.execute(
                """SELECT program_code, state, county_code, amount
                   FROM county_spending
                   ORDER BY program_code, state, county_code"""
            )
        )

    connection.close()
    connection = None
    TEMP_FILE.replace(DATA_FILE)
except RestartFromCheckpoint as error:
    if connection is not None:
        connection.close()
    TEMP_FILE.unlink(missing_ok=True)
    print(
        f"{error} Completed queries remain checkpointed in {CHECKPOINT_DIR}. "
        "The launcher will start a fresh process after its cooldown."
    )
    raise SystemExit(RESTART_EXIT_CODE) from None
except KeyboardInterrupt:
    if connection is not None:
        connection.close()
    TEMP_FILE.unlink(missing_ok=True)
    raise SystemExit(
        "County refresh interrupted. Completed program/state queries remain "
        f"checkpointed in {CHECKPOINT_DIR}; rerun the script to resume. "
        f"The existing {DATA_FILE.name} was left unchanged."
    ) from None
except Exception as error:
    if connection is not None:
        connection.close()
    TEMP_FILE.unlink(missing_ok=True)
    raise SystemExit(
        f"County refresh stopped: {error}\n"
        f"Completed program/state results are checkpointed in {CHECKPOINT_DIR}. "
        "They will be reused on restart if the input file and start date still match. "
        f"The existing {DATA_FILE.name} was left unchanged."
    ) from error

shutil.rmtree(CHECKPOINT_DIR, ignore_errors=True)
if skipped_missing_county:
    print(f"Skipped {skipped_missing_county} results without a county code in this run.")
print(f"Saved refreshed county spending data to {DATA_FILE}.")
