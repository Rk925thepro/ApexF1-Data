
import json
import urllib.request
from pathlib import Path

API_URL = "https://api.openf1.org/v1/circuits"

OUTPUT_DIR = Path("data/circuits")
OUTPUT_FILE = OUTPUT_DIR / "circuits.json"


def fetch_circuits():
    print("Fetching F1 circuit data...")

    request = urllib.request.Request(
        API_URL,
        headers={"User-Agent": "ApexF1-Data/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    return data


def save_circuits(circuits):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(circuits, file, indent=2)

    print(f"Saved {len(circuits)} circuit records.")
    print(f"Output: {OUTPUT_FILE}")


def main():
    try:
        circuits = fetch_circuits()
        save_circuits(circuits)

    except Exception as error:
        print(f"Error: {error}")


if __name__ == "__main__":
    main()
