
import json
import time
import urllib.request
from pathlib import Path

YEAR = 2026

BASE_URL = "https://api.openf1.org/v1"

OUTPUT_DIR = Path("data/laps")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def fetch_json(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "ApexF1-Data/1.0"}
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_sessions():
    url = f"{BASE_URL}/sessions?year={YEAR}"
    return fetch_json(url)


def fetch_laps(session_key):
    url = f"{BASE_URL}/laps?session_key={session_key}"
    return fetch_json(url)


def main():
    try:
        sessions = fetch_sessions()

        print(f"Found {len(sessions)} sessions.")

        for session in sessions:
            session_key = session["session_key"]

            print(f"Fetching session {session_key}...")

            laps = fetch_laps(session_key)

            output_file = OUTPUT_DIR / f"{session_key}.json"

            with output_file.open("w", encoding="utf-8") as file:
                json.dump(laps, file, indent=2)

            print(f"Saved {len(laps)} laps.")

            time.sleep(1)

        print("Lap collection complete!")

    except Exception as error:
        print(f"Error: {error}")


if __name__ == "__main__":
    main()
