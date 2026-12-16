
import json
import urllib.request
from pathlib import Path

API_URL = "https://api.openf1.org/v1/drivers"

OUTPUT_DIR = Path("data/drivers")
OUTPUT_FILE = OUTPUT_DIR / "2026.json"


def fetch_drivers():
    print("Fetching F1 driver data...")

    request = urllib.request.Request(
        API_URL,
        headers={"User-Agent": "ApexF1-Data/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    return data


def save_drivers(drivers):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(drivers, file, indent=2)

    print(f"Saved {len(drivers)} drivers.")
    print(f"Output: {OUTPUT_FILE}")


def main():
    try:
        drivers = fetch_drivers()
        save_drivers(drivers)

    except Exception as error:
        print(f"Error: {error}")


if __name__ == "__main__":
    main()
