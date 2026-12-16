
import json
import time
import urllib.request
from pathlib import Path

YEAR = 2026

BASE_URL = "https://api.openf1.org/v1"

OUTPUT_DIR = Path("data/pitstops")


def fetch_json(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "ApexF1-Data/1.0"}
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def main():
    try:
        sessions = fetch_json(
            f"{BASE_URL}/sessions?year={YEAR}"
        )

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        for session in sessions:
            session_key = session["session_key"]

            print(f"Fetching pit stops: {session_key}")

            try:
                pitstops = fetch_json(
                    f"{BASE_URL}/pit?session_key={session_key}"
                )

                output_file = OUTPUT_DIR / f"{session_key}.json"

                with output_file.open("w", encoding="utf-8") as file:
                    json.dump(pitstops, file, indent=2)

                print(f"Saved {len(pitstops)} pit records.")

            except Exception as error:
                print(f"Session {session_key}: {error}")

            time.sleep(3)

        print("Pit stop collection complete!")

    except Exception as error:
        print(f"Collection failed: {error}")


if __name__ == "__main__":
    main()
