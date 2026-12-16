
import json
import urllib.request
from pathlib import Path

YEAR = 2026

API_URL = (
    "https://api.openf1.org/v1/sessions"
    f"?year={YEAR}"
)

OUTPUT_DIR = Path("data/calendar")
OUTPUT_FILE = OUTPUT_DIR / f"{YEAR}.json"


def fetch_calendar():
    print(f"Fetching {YEAR} F1 calendar...")

    request = urllib.request.Request(
        API_URL,
        headers={"User-Agent": "ApexF1-Data/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    return data


def save_calendar(sessions):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(sessions, file, indent=2)

    print(f"Saved {len(sessions)} sessions.")
    print(f"Output: {OUTPUT_FILE}")


def main():
    try:
        sessions = fetch_calendar()
        save_calendar(sessions)

    except Exception as error:
        print(f"Error: {error}")


if __name__ == "__main__":
    main()
