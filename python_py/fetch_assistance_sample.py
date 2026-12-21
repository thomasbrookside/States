#!/usr/bin/env python3
"""Fetch 5 sample assistance listings from SAM.gov (one API request)."""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

URL = "https://api.sam.gov/assistance-listings/v1/search"
OUT = Path(__file__).resolve().parents[1] / "js_data" / "assistance_sample.json"


def main():
    key = os.environ.get("SAM_API_KEY", "").strip()
    if not key:
        sys.exit("SAM_API_KEY is empty or not set.")

    query = urllib.parse.urlencode({"api_key": key, "pageSize": 5})
    request = urllib.request.Request(
        f"{URL}?{query}",
        headers={"Accept": "application/hal+json", "User-Agent": "States-sample/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.load(response)
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8", "replace").replace(key, "***")
        sys.exit(f"SAM.gov returned HTTP {err.code}:\n{body[:1000]}")
    except (urllib.error.URLError, TimeoutError) as err:
        sys.exit(f"Could not reach SAM.gov: {getattr(err, 'reason', err)}")
    except json.JSONDecodeError:
        sys.exit("SAM.gov replied, but not with JSON.")

    records = data.get("assistanceListingsData") if isinstance(data, dict) else None
    if not records:
        sys.exit("No records in the response; existing file left unchanged.")

    text = json.dumps(data, indent=2, ensure_ascii=False)
    if key in text:
        sys.exit("The response contains the API key; nothing was saved.")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text + "\n", encoding="utf-8")
    print(f"Saved {len(records)} records to {OUT}")


if __name__ == "__main__":
    main()
