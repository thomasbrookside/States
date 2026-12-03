"""Build closed-opportunity history from the latest Grants.gov XML extract."""

import sys
import zipfile
from datetime import date
from xml.etree import ElementTree

from grants_extract import (
    DATA_DIR,
    PROJECT_DIR,
    iter_opportunity_records,
    load_program_codes,
    open_latest_xml_extract,
    parse_grants_date,
    record_program_codes,
    record_value,
    write_candidate,
)


FIELDS = [
    "OpportunityType",
    "OpportunityID",
    "OpportunityNumber",
    "Code",
    "OpportunityTitle",
    "PostDate",
    "CloseDate",
]


def collect(program_codes, today):
    rows = []
    seen = set()
    synopsis_count = 0

    with open_latest_xml_extract() as xml_stream:
        for record_type, element in iter_opportunity_records(xml_stream):
            if record_type != "OpportunitySynopsisDetail_1_0":
                continue
            synopsis_count += 1
            close_date = record_value(element, "CloseDate")
            close_day = parse_grants_date(close_date)
            if close_day is None or close_day >= today:
                continue

            opportunity_id = record_value(element, "OpportunityID")
            for program_code in record_program_codes(element, program_codes):
                key = (opportunity_id, program_code)
                if key in seen:
                    continue
                seen.add(key)
                rows.append(
                    {
                        "OpportunityType": "Closed",
                        "OpportunityID": opportunity_id,
                        "OpportunityNumber": record_value(element, "OpportunityNumber"),
                        "Code": program_code,
                        "OpportunityTitle": record_value(element, "OpportunityTitle"),
                        "PostDate": record_value(element, "PostDate"),
                        "CloseDate": close_date,
                    }
                )

    return rows, synopsis_count


def main():
    try:
        rows, synopsis_count = collect(load_program_codes(), date.today())
        write_candidate(
            rows,
            DATA_DIR / "closed_grants.csv",
            PROJECT_DIR / "js_data" / "closed_grants.js",
            "closed_grants",
            FIELDS,
        )
        print(
            f"Processed {synopsis_count} synopsis records; included "
            f"{len(rows)} closed program associations.",
            flush=True,
        )
        print(
            f"Saved the closed opportunity CSV review file in {DATA_DIR}; "
            f"website JavaScript file in {PROJECT_DIR / 'js_data'}.",
            flush=True,
        )
        return 0
    except (OSError, zipfile.BadZipFile, ElementTree.ParseError, RuntimeError, ValueError) as error:
        print(f"Unable to build closed opportunities: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
