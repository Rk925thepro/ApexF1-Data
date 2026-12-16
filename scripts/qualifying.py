
import json
import urllib.request
from pathlib import Path

YEAR = 2026
BASE_URL = (
    f"https://api.jolpi.ca/ergast/f1/"
    f"{YEAR}/qualifying.json"
)

OUTPUT_DIR = Path("data/qualifying")
OUTPUT_FILE = OUTPUT_DIR / f"{YEAR}.json"


def fetch_qualifying():
    print(f"Fetching {YEAR} qualifying data...")

    all_races = []
    offset = 0
    limit = 100

    while True:
        url = f"{BASE_URL}?limit={limit}&offset={offset}"

        request = urllib.request.Request(
            url,
            headers={"User-Agent": "ApexF1-Data/1.0"}
        )

        with urllib.request.urlopen(request, timeout=30) as response:
            raw_data = json.loads(
                response.read().decode("utf-8")
            )

        mr_data = raw_data["MRData"]
        races = mr_data["RaceTable"]["Races"]

        all_races.extend(races)

        total = int(mr_data["total"])

        print(f"Retrieved {len(all_races)} of {total}")

        if not races or len(all_races) >= total:
            break

        offset += limit

    return all_races


def save_qualifying(races):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(races, file, indent=2)

    print(f"Saved {len(races)} qualifying race records.")
    print(f"Output: {OUTPUT_FILE}")


def main():
    try:
        races = fetch_qualifying()
        save_qualifying(races)

    except Exception as error:
        print(f"Error: {error}")


if __name__ == "__main__":
    main()
