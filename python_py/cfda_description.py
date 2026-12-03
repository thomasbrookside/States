"""Export the curated program descriptions CSV as a browser data object."""

import csv
import json
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
ASSISTANCE_DIR = SCRIPT_DIR.parent / "assistance_listings"
DATA_DIR = SCRIPT_DIR / "data_results"
SOURCE_FILE = ASSISTANCE_DIR / "objectives.csv"
OUTPUT_FILE = DATA_DIR / "cfda_description.js"


def main():
    with SOURCE_FILE.open("r", newline="", encoding="utf-8-sig") as source:
        records = list(csv.DictReader(source))

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(
        "var cfda_descriptions =\n"
        + json.dumps(records, ensure_ascii=False, indent=2)
        + ";\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(records)} descriptions to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
