
import json
import urllib.request
from pathlib import Path

API_URL = "https://api.openf1.org/v1/teams"

OUTPUT_DIR = Path("data/teams")
OUTPUT_FILE = OUTPUT_DIR / "2026.json"


def fetch_teams():
    print("Fetching F1 team data...")

    request = urllib.request.Request(
        API_URL,
        headers={"User-Agent": "ApexF1-Data/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    return data


def save_teams(teams):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(teams, file, indent=2)

    print(f"Saved {len(teams)} team records.")
    print(f"Output: {OUTPUT_FILE}")


def main():
    try:
        teams = fetch_teams()
        save_teams(teams)

    except Exception as error:
        print(f"Error: {error}")


if __name__ == "__main__":
    main()
