#!/usr/bin/env python3
"""Download all Active SAM.gov assistance listings, keeping selected fields."""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

URL = "https://api.sam.gov/assistance-listings/v1/search"
OUT = Path(__file__).resolve().parents[1] / "js_data" / "assistance_listings.json"
PAGE_SIZE = 1000
MAX_REQUESTS = 5              # half of a 10-per-day quota
MAX_BYTES = 45 * 1024 * 1024  # stay under GitHub's 50 MB warning


def get_page(key, page):
    query = urllib.parse.urlencode(
        {"api_key": key, "status": "Active", "pageSize": PAGE_SIZE, "pageNumber": page})
    request = urllib.request.Request(
        f"{URL}?{query}",
        headers={"Accept": "application/hal+json", "User-Agent": "States/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return json.load(response)
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8", "replace").replace(key, "***")
        sys.exit(f"Page {page}: HTTP {err.code}\n{body[:1000]}")
    except (OSError, ValueError) as err:
        sys.exit(f"Page {page} failed: {str(err).replace(key, '***')}")


def obj(value):
    return value if isinstance(value, dict) else {}


def codes(items):
    return [obj(i).get("code") for i in items or []]


def trim(r):
    org = obj(r.get("federalOrganization"))
    overview = obj(r.get("overview"))
    mission = obj(overview.get("missionSubCategories"))
    primary = obj(mission.get("primary") or mission.get("Primary"))
    other = mission.get("other") or mission.get("Other")
    money = obj(r.get("financialInformation"))
    criteria = obj(r.get("criteriaForApplying"))
    applicant = obj(criteria.get("applicant"))
    beneficiary = obj(criteria.get("beneficiary"))
    return {
        "status": r.get("status"),
        "assistanceListingId": r.get("assistanceListingId"),
        "title": r.get("title"),
        "departmentCode": org.get("departmentCode"),
        "agencyCode": org.get("agencyCode"),
        "programWebPage": r.get("programWebPage"),
        "objective": overview.get("objective"),
        "missionSubCategoryCodes": {"primary": primary.get("code"), "other": codes(other)},
        "isFundedCurrentFY": money.get("isFundedCurrentFY"),
        "obligations": [
            {"assistanceTypeCode": obj(obj(o).get("assistanceType")).get("code"),
             "awardAmountBasisCodes": codes(obj(o).get("awardAmountBasis"))}
            for o in money.get("obligations") or []],
        "applicantTypeCodes": codes(applicant.get("types")),
        "beneficiaryTypeCodes": codes(beneficiary.get("types")),
        "isSameAsApplicant": beneficiary.get("isSameAsApplicant"),
        "formulaAndMatching": obj(r.get("compliance")).get("formulaAndMatching"),
    }


def main():
    key = os.environ.get("SAM_API_KEY", "").strip()
    if not key:
        sys.exit("SAM_API_KEY is empty or not set.")

    found, total = {}, None
    for page in range(1, MAX_REQUESTS + 1):
        data = get_page(key, page)
        rows = data.get("assistanceListingsData") or []
        total = data.get("totalRecords")
        if not isinstance(total, int) or not rows:
            break
        if total > PAGE_SIZE * MAX_REQUESTS:
            sys.exit(f"{total} records is more than the request cap allows.")
        for r in rows:
            found[r.get("assistanceListingId")] = trim(r)
        print(f"Page {page}: {len(rows)} rows, {len(found)} of {total} collected")
        if len(found) >= total:
            break

    if not total or len(found) < total:
        sys.exit(f"Incomplete ({len(found)} of {total}); nothing saved.")

    lines = ",\n".join(
        json.dumps(found[i], ensure_ascii=False, separators=(",", ":"))
        for i in sorted(found, key=str))
    text = f'{{"totalRecords":{len(found)},"assistanceListingsData":[\n{lines}\n]}}\n'
    size = len(text.encode("utf-8"))
    if key in text or size > MAX_BYTES:
        sys.exit(f"Not saved: file is too large ({size} bytes) or contains the key.")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"Saved {len(found)} listings, {size / 1048576:.1f} MB, to {OUT}")


if __name__ == "__main__":
    main()