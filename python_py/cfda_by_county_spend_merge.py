import pandas as pd
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "data_results"
SPEND_FILE = DATA_DIR / "cfda_by_county_spend.csv"
TEMP_FILE = DATA_DIR / "cfda_by_county_spend_merge.csv.tmp"
DATA_FILE = DATA_DIR / "cfda_by_county_spend_merge.csv"
STATE_FIPS_FILE = DATA_DIR / "FIPS_State_Codes.csv"
COUNTY_FIPS_FILE = DATA_DIR / "FIPS_County_Codes.csv"
COUNTY_NAMES_FILE = DATA_DIR / "US_County_FIPS_Names.csv"

state_fips = pd.read_csv(STATE_FIPS_FILE, dtype={"FIPS Code": str})
county_fips = pd.read_csv(COUNTY_FIPS_FILE, dtype={"County": str})
state_counties = pd.merge(state_fips, county_fips, on="State")
state_counties["FIPS_County"] = (
    state_counties["FIPS Code"].str.zfill(2)
    + state_counties["County"].str.zfill(3)
)
state_counties["State_County"] = (
    state_counties["State"].astype(str).str.strip()
    + state_counties["County"].astype(str).str.zfill(3)
)

county_spending = pd.read_csv(
    SPEND_FILE,
    dtype={"Code": str, "State": str, "County": str},
)
county_spending["State_County"] = (
    county_spending["State"].astype(str).str.strip()
    + county_spending["County"].astype(str).str.zfill(3)
)

spending_with_fips = pd.merge(
    state_counties,
    county_spending,
    on="State_County",
)
county_names = pd.read_csv(COUNTY_NAMES_FILE, dtype={"FIPS": str})
county_names.rename(
    columns={"FIPS": "FIPS_County", "Name": "County_Name"},
    inplace=True,
)
spending_with_names = pd.merge(
    spending_with_fips,
    county_names,
    on="FIPS_County",
)

result = spending_with_names[["FIPS_County", "Amount", "County_Name", "Code"]].copy()
result.rename(columns={"FIPS_County": "id"}, inplace=True)
result["Amount"] = pd.to_numeric(result["Amount"], errors="coerce")
result = result[result["Amount"].notna() & (result["Amount"] >= 0)].copy()

result.to_csv(TEMP_FILE, index=False)
TEMP_FILE.replace(DATA_FILE)
print(f"Saved merged county spending data to {DATA_FILE}.")
