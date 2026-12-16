
import json
import urllib.request
from pathlib import Path

YEAR = 2026

API_URL = (
    f"https://api.jolpi.ca/ergast/f1/"
    f"{YEAR}/constructorstandings.json?limit=100"
)

OUTPUT_DIR = Path("data/standings")
OUTPUT_FILE = OUTPUT_DIR / f"{YEAR}_constructors.json"


def fetch_standings():
    print(f"Fetching {YEAR} constructor standings...")

    request = urllib.request.Request(
        API_URL,
        headers={"User-Agent": "ApexF1-Data/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        raw_data = json.loads(
            response.read().decode("utf-8")
        )

    standings = (
        raw_data["MRData"]["StandingsTable"]
        ["StandingsLists"]
    )

    if not standings:
        return []

    return standings[0]["ConstructorStandings"]


def save_standings(standings):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(standings, file, indent=2)

    print(f"Saved {len(standings)} constructor standings.")
    print(f"Output: {OUTPUT_FILE}")


def main():
    try:
        standings = fetch_standings()
        save_standings(standings)

    except Exception as error:
        print(f"Error: {error}")


if __name__ == "__main__":
    main()
