"""Prepare legacy structured formula data and narrative fallback data.

The browser pages continue to use ``formula`` for listings with the legacy
JSON structure. Current Assistance Listings provide formula detail as plain
text, so this script writes those details to ``formula_narrative.js`` only for
spend-backed program codes that do not already have a legacy formula record.
"""

import csv
import json
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
DATA_DIR = SCRIPT_DIR / "data_results"
LISTINGS_FILE = PROJECT_DIR / "assistance_listings" / "AssistanceListings_DataGov_PUBLIC_CURRENT.csv"
SPEND_FILE = DATA_DIR / "cfda_by_state_spend.csv"
LEGACY_FORMULA_CANDIDATES = [DATA_DIR / "formula.js", PROJECT_DIR / "js_data" / "formula.js"]
FORMULA_OUTPUT = DATA_DIR / "formula.js"
NARRATIVE_OUTPUT = DATA_DIR / "formula_narrative.js"
FORMULA_COLUMN = "Formula and Matching Requirements (101)"


def load_legacy_formula():
    for path in LEGACY_FORMULA_CANDIDATES:
        if path.exists():
            source = path.read_text(encoding="utf-8-sig")
            array_start = source.find("[")
            array_end = source.rfind("]")
            if array_start < 0 or array_end < array_start:
                raise ValueError(f"Could not find the formula JSON array in {path}")
            records = json.loads(source[array_start : array_end + 1])
            return source, records
    raise FileNotFoundError("No existing structured formula.js was found")


def main():
    if not LISTINGS_FILE.exists():
        raise FileNotFoundError(f"Missing current Assistance Listings CSV: {LISTINGS_FILE}")
    if not SPEND_FILE.exists():
        raise FileNotFoundError(f"Missing state spending CSV: {SPEND_FILE}")

    legacy_source, legacy_records = load_legacy_formula()
    legacy_codes = {str(row.get("Code", "")).strip() for row in legacy_records}

    with SPEND_FILE.open("r", newline="", encoding="utf-8-sig") as file:
        spend_codes = {str(row.get("Code", "")).strip() for row in csv.DictReader(file)}

    narrative_by_code = {}
    with LISTINGS_FILE.open("r", newline="", encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            code = str(row.get("Program Number", "")).strip()
            text = row.get(FORMULA_COLUMN) or ""
            if code and code in spend_codes and code not in legacy_codes and text.strip():
                narrative_by_code.setdefault(code, text)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    # Preserve the existing structured source exactly; it remains the primary UI path.
    FORMULA_OUTPUT.write_text(legacy_source, encoding="utf-8")
    narrative = [{"Code": code, "formulaText": text} for code, text in sorted(narrative_by_code.items())]
    NARRATIVE_OUTPUT.write_text(
        "var formula_narrative =\n" + json.dumps(narrative, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )
    print(f"Preserved {len(legacy_records)} legacy formula records")
    print(f"Wrote {len(narrative)} spend-backed narrative formula records")


if __name__ == "__main__":
    main()
