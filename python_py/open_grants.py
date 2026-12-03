"""Build current opportunity and forecast candidates from Grants.gov XML."""

import sys
from datetime import date
import zipfile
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


CURRENT_FIELDS = [
    "OpportunityType",
    "OpportunityID",
    "OpportunityNumber",
    "Code",
    "OpportunityTitle",
    "PostDate",
    "CloseDate",
]
FORECAST_FIELDS = [
    "OpportunityType",
    "OpportunityID",
    "OpportunityNumber",
    "Code",
    "OpportunityTitle",
    "EstimatedSynopsisPostDate",
    "EstimatedSynopsisCloseDate",
]


def make_record(element, program_code, opportunity_type, post_field, close_field):
    return {
        "OpportunityType": opportunity_type,
        "OpportunityID": record_value(element, "OpportunityID"),
        "OpportunityNumber": record_value(element, "OpportunityNumber"),
        "Code": program_code,
        "OpportunityTitle": record_value(element, "OpportunityTitle"),
        post_field: record_value(element, post_field),
        close_field: record_value(element, close_field),
    }


def collect(program_codes, today):
    current_rows = []
    forecast_rows = []
    seen_current = set()
    seen_forecasts = set()
    synopsis_count = 0
    forecast_count = 0

    with open_latest_xml_extract() as xml_stream:
        for record_type, element in iter_opportunity_records(xml_stream):
            if record_type == "OpportunitySynopsisDetail_1_0":
                synopsis_count += 1
                close_date = record_value(element, "CloseDate")
                close_day = parse_grants_date(close_date)
                if close_day is None or close_day <= today:
                    continue
                target_rows = current_rows
                seen = seen_current
                opportunity_type = "Current"
                post_field = "PostDate"
                close_field = "CloseDate"
            else:
                forecast_count += 1
                estimated_post = record_value(element, "EstimatedSynopsisPostDate")
                estimated_close = record_value(element, "EstimatedSynopsisCloseDate")
                post_day = parse_grants_date(estimated_post)
                close_day = parse_grants_date(estimated_close)

                # Forecasts are planned notices, not active synopses. Keep them
                # separate and use their estimated dates for future relevance.
                is_upcoming = (
                    (close_day is not None and close_day > today)
                    or (close_day is None and post_day is not None and post_day > today)
                )
                if not is_upcoming:
                    continue
                target_rows = forecast_rows
                seen = seen_forecasts
                opportunity_type = "Forecast"
                post_field = "EstimatedSynopsisPostDate"
                close_field = "EstimatedSynopsisCloseDate"

            opportunity_id = record_value(element, "OpportunityID")
            for program_code in record_program_codes(element, program_codes):
                key = (opportunity_id, program_code)
                if key in seen:
                    continue
                seen.add(key)
                target_rows.append(
                    make_record(
                        element,
                        program_code,
                        opportunity_type,
                        post_field,
                        close_field,
                    )
                )

    return current_rows, forecast_rows, synopsis_count, forecast_count


def main():
    try:
        program_codes = load_program_codes()
        current_rows, forecast_rows, synopsis_count, forecast_count = collect(
            program_codes, date.today()
        )
        write_candidate(
            current_rows,
            DATA_DIR / "current_grants.csv",
            PROJECT_DIR / "js_data" / "current_grants.js",
            "current_grants",
            CURRENT_FIELDS,
        )
        write_candidate(
            forecast_rows,
            DATA_DIR / "forecast_grants.csv",
            PROJECT_DIR / "js_data" / "forecast_grants.js",
            "forecast_grants",
            FORECAST_FIELDS,
        )
        print(
            f"Processed {synopsis_count} synopsis and {forecast_count} forecast "
            f"records. Included {len(current_rows)} current and "
            f"{len(forecast_rows)} forecast program associations.",
            flush=True,
        )
        print(
            f"Saved current and forecast CSV review files in {DATA_DIR}; "
            f"website JavaScript files in {PROJECT_DIR / 'js_data'}.",
            flush=True,
        )
        return 0
    except (OSError, zipfile.BadZipFile, ElementTree.ParseError, RuntimeError, ValueError) as error:
        print(f"Unable to build current and forecast opportunities: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
