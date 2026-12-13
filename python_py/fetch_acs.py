
import os
import json
import requests
from pathlib import Path

# --------------------------------------------------
# Configuration
# --------------------------------------------------

# Latest available ACS 5-year release as of Dec. 2026
ACS_YEAR = "2024"

BASE_URL = (
    f"https://api.census.gov/data/{ACS_YEAR}/acs/acs5/subject"
)

API_KEY = os.environ["CENSUS_API_KEY"]

OUTPUT_DIR = Path("data")

# ACS Subject Table variables
VARIABLES = [
    "S0101_C01_001E",
    "S0102_C02_001E",
    "S0102_C02_008E",
    "S0101_C01_030E",
    "S0101_C01_004E",
    "S0101_C05_024E",
    "S0101_C01_022E",
    "S0101_C05_001E",
    "S1701_C02_001E",
    "S0601_C01_016E",
    "S2701_C04_001E",
    "S1810_C02_001E",
    "S0101_C01_002E",
    "S2201_C03_001E",
    "S2101_C03_001E",
    "S2401_C01_030E",
    "S0101_C01_007E",
    "S1701_C01_042E",
    "S0601_C01_018E",
    "S0102_C02_010E",
    "S0101_C01_005E",
    "S0101_C01_012E",
    "S0101_C01_011E",
    "S0101_C01_010E",
    "S0101_C01_009E",
    "S0101_C01_008E"
]

# FIPS codes for all 50 states
STATE_FIPS = {
    "01", "02", "04", "05", "06", "08", "09", "10",
    "12", "13", "15", "16", "17", "18", "19", "20",
    "21", "22", "23", "24", "25", "26", "27", "28",
    "29", "30", "31", "32", "33", "34", "35", "36",
    "37", "38", "39", "40", "41", "42", "44", "45",
    "46", "47", "48", "49", "50", "51", "53", "54",
    "55", "56"
}


# --------------------------------------------------
# Census API retrieval
# --------------------------------------------------

def fetch_data(geography):

    params = {
        "get": ",".join(VARIABLES),
        "for": geography,
        "key": API_KEY
    }

    if geography == "county:*":
        params["in"] = "state:*"

    response = requests.get(
        BASE_URL,
        params=params,
        timeout=120
    )

    if not response.ok:
        raise RuntimeError(
            f"Census API error ({response.status_code}): "
            f"{response.text[:500]}"
        )

    result = response.json()

    headers = result[0]

    return [
        dict(zip(headers, row))
        for row in result[1:]
    ]


# --------------------------------------------------
# County-level retrieval
# --------------------------------------------------

def fetch_counties():

    print("Retrieving county-level ACS data...")

    records = fetch_data("county:*")

    # Keep only the 50 states
    records = [
        record for record in records
        if record["state"] in STATE_FIPS
    ]

    # Sort by state and county FIPS
    records.sort(
        key=lambda x: (x["state"], x["county"])
    )

    REPO_DIR = Path(__file__).resolve().parent.parent
    OUTPUT_DIR = REPO_DIR / "js_data"
    output_file = OUTPUT_DIR / "acs_counties.json"

    with open(output_file, "w") as f:
        json.dump(records, f, separators=(",", ":"))

    print(
        f"Saved {len(records)} county records "
        f"to {output_file}"
    )


# --------------------------------------------------
# State-level retrieval
# --------------------------------------------------

def fetch_states():

    print("Retrieving state-level ACS data...")

    records = fetch_data("state:*")

    # Keep only the 50 states
    records = [
        record for record in records
        if record["state"] in STATE_FIPS
    ]

    # Sort by state FIPS
    records.sort(key=lambda x: x["state"])

    REPO_DIR = Path(__file__).resolve().parent.parent
    OUTPUT_DIR = REPO_DIR / "js_data"
    output_file = OUTPUT_DIR / "acs_states.json"

    with open(output_file, "w") as f:
        json.dump(records, f, separators=(",", ":"))

    print(
        f"Saved {len(records)} state records "
        f"to {output_file}"
    )


# --------------------------------------------------
# Main execution
# --------------------------------------------------

def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"ACS {ACS_YEAR} Subject Tables")
    print(f"Retrieving {len(VARIABLES)} variables")
    print("----------------------------------")

    fetch_counties()
    fetch_states()

    print("----------------------------------")
    print("ACS retrieval complete.")


if __name__ == "__main__":
    main()
