"""Collect program/county recipient matches and current recipient profiles.

Run from the States folder with:
    python python_py\\cfda_by_county_recipients.py

The script uses the completed county-spending file to limit searches to
program/county combinations with spending. Search pages and recipient profiles
are checkpointed in SQLite so the script can be safely rerun after a failure.
"""

import csv
import hashlib
import json
import sqlite3
import sys
import time
from datetime import date
from pathlib import Path

import requests


SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "data_results"
COUNTY_SPEND_FILE = DATA_DIR / "cfda_by_county_spend.csv"
PARAMS_FILE = SCRIPT_DIR / "params.json"
OUTPUT_FILE = DATA_DIR / "cfda_by_county_recipients.csv"
TEMP_OUTPUT_FILE = OUTPUT_FILE.with_suffix(".csv.tmp")
CHECKPOINT_DIR = DATA_DIR / ".cfda_by_county_recipients_checkpoint"
CHECKPOINT_DB = CHECKPOINT_DIR / "progress.sqlite3"

RECIPIENT_SEARCH_URL = (
    "https://api.usaspending.gov/api/v2/search/spending_by_category/recipient/"
)
RECIPIENT_PROFILE_URL = "https://api.usaspending.gov/api/v2/recipient/{recipient_id}/"

PAGE_SIZE = 100
MAX_ATTEMPTS = 5
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
REQUEST_TIMEOUT_SECONDS = 60
BETWEEN_REQUESTS_SECONDS = 0.2
AWARD_TYPE_CODES = ["02", "03", "04", "05", "06", "10", "11"]


class RecipientProfileUnavailable(Exception):
    """The API has no profile for a recipient ID returned by search."""


def load_inputs():
    if not COUNTY_SPEND_FILE.is_file():
        raise RuntimeError(f"Required input file does not exist: {COUNTY_SPEND_FILE}")
    if not PARAMS_FILE.is_file():
        raise RuntimeError(f"Required parameter file does not exist: {PARAMS_FILE}")

    with PARAMS_FILE.open("r", encoding="utf-8") as source:
        start_date = json.load(source)["startdate"]

    pairs = set()
    with COUNTY_SPEND_FILE.open("r", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        required = {"Code", "State", "County"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise RuntimeError(
                f"Expected columns {', '.join(sorted(required))} in {COUNTY_SPEND_FILE}."
            )
        for row in reader:
            code = (row.get("Code") or "").strip()
            state = (row.get("State") or "").strip().upper()
            county = (row.get("County") or "").strip()
            if code and state and county:
                pairs.add((code, state, county.zfill(3)))

    if not pairs:
        raise RuntimeError(f"No program/county pairs found in {COUNTY_SPEND_FILE}.")

    digest = hashlib.sha256()
    digest.update(COUNTY_SPEND_FILE.read_bytes())
    digest.update(start_date.encode("utf-8"))
    return sorted(pairs), start_date, digest.hexdigest()


def setup_database(connection, pairs, start_date, input_hash):
    connection.execute(
        "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS searches (
            program_code TEXT NOT NULL,
            state TEXT NOT NULL,
            county_fips TEXT NOT NULL,
            next_page INTEGER NOT NULL DEFAULT 1,
            is_complete INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (program_code, state, county_fips)
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS recipient_matches (
            program_code TEXT NOT NULL,
            state TEXT NOT NULL,
            county_fips TEXT NOT NULL,
            recipient_key TEXT NOT NULL,
            recipient_id TEXT,
            recipient_name TEXT,
            amount TEXT,
            PRIMARY KEY (program_code, state, county_fips, recipient_key)
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS recipient_profiles (
            recipient_id TEXT PRIMARY KEY,
            recipient_name TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            attempts INTEGER NOT NULL DEFAULT 0,
            last_error TEXT,
            profile_json TEXT
        )"""
    )

    settings = dict(connection.execute("SELECT key, value FROM settings"))
    if settings:
        if settings.get("input_sha256") != input_hash:
            raise RuntimeError(
                "The county-spending input or start date changed after this run began. "
                f"Keep the checkpoint at {CHECKPOINT_DIR} for its current run, or "
                "remove that directory to discard it and start over."
            )
        end_date = settings["end_date"]
    else:
        end_date = date.today().isoformat()
        connection.executemany(
            "INSERT INTO settings (key, value) VALUES (?, ?)",
            [
                ("input_sha256", input_hash),
                ("start_date", start_date),
                ("end_date", end_date),
            ],
        )
        connection.executemany(
            """INSERT INTO searches
               (program_code, state, county_fips) VALUES (?, ?, ?)""",
            pairs,
        )
        connection.commit()
    return start_date, end_date


def request_json(session, method, url, *, json_body=None):
    last_error = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            if method == "POST":
                response = session.post(
                    url, json=json_body, timeout=REQUEST_TIMEOUT_SECONDS
                )
            else:
                response = session.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
            if method == "GET" and response.status_code == 404:
                raise RecipientProfileUnavailable(
                    f"No recipient profile found at {url}."
                )
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("The API returned a non-object JSON response.")
            time.sleep(BETWEEN_REQUESTS_SECONDS)
            return payload
        except requests.exceptions.SSLError:
            raise
        except (requests.RequestException, ValueError) as error:
            response = getattr(error, "response", None)
            status = getattr(response, "status_code", None)
            retryable = status is None or status in RETRYABLE_STATUS_CODES
            if not retryable or attempt == MAX_ATTEMPTS:
                raise RuntimeError(
                    f"{method} {url} failed after {attempt} attempt(s): {error}"
                ) from error
            last_error = error
            delay = min(2 ** attempt, 30)
            print(
                f"Temporary USAspending API error; retrying in {delay} seconds "
                f"(attempt {attempt + 1} of {MAX_ATTEMPTS}): {error}",
                flush=True,
            )
            time.sleep(delay)
    raise RuntimeError(f"Request failed: {last_error}")


def collect_search_pages(connection, session, start_date, end_date):
    pending = connection.execute(
        """SELECT program_code, state, county_fips, next_page
           FROM searches WHERE is_complete = 0
           ORDER BY program_code, state, county_fips"""
    ).fetchall()
    total = len(pending)
    print(f"Searching {total} unfinished program/county combinations.", flush=True)

    for index, (program_code, state, county_fips, page) in enumerate(pending, 1):
        while True:
            request_body = {
                "filters": {
                    "program_numbers": [program_code],
                    "award_type_codes": AWARD_TYPE_CODES,
                    "recipient_locations": [
                        {"country": "USA", "state": state, "county": county_fips}
                    ],
                    "time_period": [
                        {"start_date": start_date, "end_date": end_date}
                    ],
                },
                "category": "recipient",
                "spending_level": "transactions",
                "limit": PAGE_SIZE,
                "page": page,
            }
            result = request_json(
                session, "POST", RECIPIENT_SEARCH_URL, json_body=request_body
            )
            results = result.get("results")
            metadata = result.get("page_metadata")
            if not isinstance(results, list) or not isinstance(metadata, dict):
                raise RuntimeError(
                    f"Invalid recipient search response for {program_code}, "
                    f"{state}/{county_fips}, page {page}."
                )
            has_next = metadata.get("hasNext")
            if not isinstance(has_next, bool):
                raise RuntimeError(
                    f"Missing pagination status for {program_code}, "
                    f"{state}/{county_fips}, page {page}."
                )

            with connection:
                for item in results:
                    if not isinstance(item, dict):
                        continue
                    raw_id = item.get("recipient_id")
                    recipient_id = str(raw_id).strip() if raw_id else None
                    name = item.get("name")
                    name = str(name).strip() if name is not None else ""
                    amount = item.get("amount")
                    amount = "" if amount is None else str(amount)
                    recipient_key = recipient_id or f"NO_ID:{name}"
                    connection.execute(
                        """INSERT OR REPLACE INTO recipient_matches
                           (program_code, state, county_fips, recipient_key,
                            recipient_id, recipient_name, amount)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (
                            program_code,
                            state,
                            county_fips,
                            recipient_key,
                            recipient_id,
                            name,
                            amount,
                        ),
                    )
                    if recipient_id:
                        connection.execute(
                            """INSERT OR IGNORE INTO recipient_profiles
                               (recipient_id, recipient_name) VALUES (?, ?)""",
                            (recipient_id, name),
                        )

                connection.execute(
                    """UPDATE searches SET next_page = ?, is_complete = ?
                       WHERE program_code = ? AND state = ? AND county_fips = ?""",
                    (
                        page + 1 if has_next else page,
                        0 if has_next else 1,
                        program_code,
                        state,
                        county_fips,
                    ),
                )

            if not has_next:
                break
            page += 1

        if index % 50 == 0 or index == total:
            print(
                f"Completed recipient searches for {index}/{total} remaining "
                f"program/county combinations.",
                flush=True,
            )


def collect_profiles(connection, session):
    pending = connection.execute(
        """SELECT recipient_id, recipient_name FROM recipient_profiles
           WHERE status = 'pending' ORDER BY recipient_id"""
    ).fetchall()
    total = len(pending)
    print(f"Fetching profiles for {total} distinct recipient IDs.", flush=True)

    for index, (recipient_id, recipient_name) in enumerate(pending, 1):
        try:
            profile = request_json(
                session,
                "GET",
                RECIPIENT_PROFILE_URL.format(recipient_id=recipient_id),
            )
        except RecipientProfileUnavailable as error:
            with connection:
                connection.execute(
                    """UPDATE recipient_profiles SET status = 'unavailable',
                       attempts = attempts + 1, last_error = ?
                       WHERE recipient_id = ?""",
                    (str(error)[:2000], recipient_id),
                )
            continue
        except Exception as error:
            with connection:
                connection.execute(
                    """UPDATE recipient_profiles SET attempts = attempts + 1,
                       last_error = ? WHERE recipient_id = ?""",
                    (str(error)[:2000], recipient_id),
                )
            raise RuntimeError(
                f"Stopped while retrieving recipient profile {recipient_id}. "
                "Earlier profiles and search pages remain checkpointed; rerun "
                "this script to resume."
            ) from error

        profile_name = profile.get("name") or recipient_name
        with connection:
            connection.execute(
                """UPDATE recipient_profiles SET recipient_name = ?, status = 'complete',
                   attempts = attempts + 1, last_error = NULL, profile_json = ?
                   WHERE recipient_id = ?""",
                (str(profile_name), json.dumps(profile, ensure_ascii=False), recipient_id),
            )

        if index % 100 == 0 or index == total:
            print(f"Fetched {index}/{total} recipient profiles.", flush=True)


def export_csv(connection):
    TEMP_OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "Program",
        "State",
        "County FIPS",
        "Recipient ID",
        "Recipient Name",
        "Search Amount",
        "Profile Status",
        "Address Line 1",
        "Address Line 2",
        "Address Line 3",
        "City",
        "Recipient County",
        "State Code",
        "ZIP",
        "ZIP4",
        "Country",
        "UEI",
        "DUNS",
        "Recipient Level",
    ]
    rows = connection.execute(
        """SELECT m.program_code, m.state, m.county_fips, m.recipient_id,
                  m.recipient_name, m.amount, p.status, p.profile_json
           FROM recipient_matches AS m
           LEFT JOIN recipient_profiles AS p ON p.recipient_id = m.recipient_id
           ORDER BY m.program_code, m.state, m.county_fips, m.recipient_name"""
    )

    with TEMP_OUTPUT_FILE.open("w", newline="", encoding="utf-8-sig") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        for program, state, county, recipient_id, name, amount, status, profile_json in rows:
            profile = json.loads(profile_json) if profile_json else {}
            location = profile.get("location") or {}
            writer.writerow(
                {
                    "Program": program,
                    "State": state,
                    "County FIPS": county,
                    "Recipient ID": recipient_id or "",
                    "Recipient Name": name or profile.get("name") or "",
                    "Search Amount": amount,
                    "Profile Status": (
                        "no recipient ID" if not recipient_id else status or "pending"
                    ),
                    "Address Line 1": location.get("address_line1") or "",
                    "Address Line 2": location.get("address_line2") or "",
                    "Address Line 3": location.get("address_line3") or "",
                    "City": location.get("city_name") or "",
                    "Recipient County": location.get("county_name") or "",
                    "State Code": location.get("state_code") or "",
                    "ZIP": location.get("zip") or "",
                    "ZIP4": location.get("zip4") or "",
                    "Country": location.get("country_name") or "",
                    "UEI": profile.get("uei") or "",
                    "DUNS": profile.get("duns") or "",
                    "Recipient Level": profile.get("recipient_level") or "",
                }
            )

    TEMP_OUTPUT_FILE.replace(OUTPUT_FILE)


def main():
    pairs, configured_start_date, input_hash = load_inputs()
    CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(CHECKPOINT_DB)
    try:
        start_date, end_date = setup_database(
            connection, pairs, configured_start_date, input_hash
        )
        print(
            f"Using {len(pairs)} unique program/county pairs, "
            f"from {start_date} through {end_date}.",
            flush=True,
        )
        with requests.Session() as session:
            collect_search_pages(connection, session, start_date, end_date)
            collect_profiles(connection, session)
        export_csv(connection)
        print(f"Saved recipient and address data to {OUTPUT_FILE}.", flush=True)
    except KeyboardInterrupt:
        TEMP_OUTPUT_FILE.unlink(missing_ok=True)
        print(
            f"Interrupted. Search pages and completed profiles remain checkpointed "
            f"in {CHECKPOINT_DIR}; rerun the script to resume.",
            file=sys.stderr,
        )
        return 130
    except Exception as error:
        TEMP_OUTPUT_FILE.unlink(missing_ok=True)
        print(
            f"Recipient collection stopped: {error}\n"
            f"Completed work remains checkpointed in {CHECKPOINT_DIR}; "
            "rerun the script to resume. The existing output file was left unchanged.",
            file=sys.stderr,
        )
        return 1
    finally:
        connection.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
