
import json
import urllib.request
from pathlib import Path

YEAR = 2026

API_URL = (
    f"https://api.jolpi.ca/ergast/f1/"
    f"{YEAR}/results.json?limit=1000"
)

OUTPUT_DIR = Path("data/races")
OUTPUT_FILE = OUTPUT_DIR / f"{YEAR}.json"


def fetch_results():
    print(f"Fetching {YEAR} race results...")

    request = urllib.request.Request(
        API_URL,
        headers={"User-Agent": "ApexF1-Data/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        raw_data = json.loads(
            response.read().decode("utf-8")
        )

    races = raw_data["MRData"]["RaceTable"]["Races"]

    return races


def save_results(races):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(races, file, indent=2)

    print(f"Saved {len(races)} race records.")
    print(f"Output: {OUTPUT_FILE}")


def main():
    try:
        races = fetch_results()
        save_results(races)

    except Exception as error:
        print(f"Error: {error}")


if __name__ == "__main__":
    main()
