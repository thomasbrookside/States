"""Run the county refresh and restart it from its checkpoint after API outages."""

import subprocess
import sys
import time
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
REFRESH_SCRIPT = SCRIPT_DIR / "cfda_by_county_spend.py"
RESTART_EXIT_CODE = 75
RESTART_DELAY_SECONDS = 60


def main():
    while True:
        print("Starting county-spending refresh process.", flush=True)
        result = subprocess.run([sys.executable, str(REFRESH_SCRIPT)])

        if result.returncode == 0:
            print("County-spending refresh completed.", flush=True)
            return 0

        if result.returncode != RESTART_EXIT_CODE:
            print(
                f"County refresh stopped with exit code {result.returncode}; "
                "the launcher will not retry this error.",
                flush=True,
            )
            return result.returncode if result.returncode > 0 else 130

        print(
            f"Waiting {RESTART_DELAY_SECONDS} seconds before starting a fresh "
            "process. The saved checkpoint will be reused.",
            flush=True,
        )
        try:
            time.sleep(RESTART_DELAY_SECONDS)
        except KeyboardInterrupt:
            print("Automatic restart cancelled by user.", flush=True)
            return 130


if __name__ == "__main__":
    raise SystemExit(main())
