
"""
ApexF1 Data - Master Collector
Collects F1 data from OpenF1 and Jolpica into one JSON file.

Python standard library only. No pip installs required.
"""

import json
import os
import time
import urllib.parse
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path


# ============================================================
# CONFIGURATION
# ============================================================

YEAR = int(os.getenv("APEXF1_YEAR", "2026"))

OPENF1_BASE = "https://api.openf1.org/v1"
JOLPICA_BASE = "https://api.jolpi.ca/ergast/f1"

OUTPUT_FILE = Path("data/ApexF1.json")

# Set this to a driver number to collect telemetry and location.
# Example: APEXF1_TELEMETRY_DRIVER=4
TELEMETRY_DRIVER = os.getenv("APEXF1_TELEMETRY_DRIVER")

# 0 means collect every session returned by OpenF1.
# Use a smaller number for testing.
MAX_SESSIONS = int(os.getenv("APEXF1_MAX_SESSIONS", "0"))

REQUEST_DELAY = 0.15
JOLPICA_PAGE_SIZE = 100


# ============================================================
# HTTP HELPERS
# ============================================================

def get_json(url, retries=3):
    """Download JSON from an API with basic retry handling."""

    headers = {
        "User-Agent": "ApexF1-Data/1.0",
        "Accept": "application/json"
    }

    for attempt in range(retries):
        try:
            request = urllib.request.Request(
                url,
                headers=headers
            )

            with urllib.request.urlopen(
                request,
                timeout=45
            ) as response:
                return json.loads(response.read().decode("utf-8"))

        except (
            urllib.error.HTTPError,
            urllib.error.URLError,
            TimeoutError,
            json.JSONDecodeError
        ) as error:

            print(f"Request failed ({attempt + 1}/{retries}): {error}")

            if attempt < retries - 1:
                time.sleep(2 ** attempt)

    return None


def openf1(endpoint, params=None):
    """Request data from OpenF1."""

    params = params or {}

    query = urllib.parse.urlencode(params)

    url = f"{OPENF1_BASE}/{endpoint}"

    if query:
        url += "?" + query

    time.sleep(REQUEST_DELAY)

    result = get_json(url)

    if result is None:
        print(f"  Could not retrieve OpenF1: {endpoint}")
        return []

    if not isinstance(result, list):
        return []

    return result


def jolpica(endpoint):
    """Download every page of a Jolpica endpoint."""

    all_items = []
    offset = 0

    while True:
        params = {
            "limit": JOLPICA_PAGE_SIZE,
            "offset": offset
        }

        query = urllib.parse.urlencode(params)

        url = (
            f"{JOLPICA_BASE}/{endpoint}"
            f"?{query}"
        )

        time.sleep(REQUEST_DELAY)

        payload = get_json(url)

        if not payload:
            break

        mrdata = payload.get("MRData", {})

        # Find the table containing the requested information.
        table = None

        for key, value in mrdata.items():
            if key.endswith("Table") and isinstance(value, dict):
                table = value
                break

        if table is None:
            break

        # Find the list inside that table.
        items = None

        for value in table.values():
            if isinstance(value, list):
                items = value
                break

        if not items:
            break

        all_items.extend(items)

        total = int(mrdata.get("total", len(all_items)))

        print(
            f"  Jolpica {endpoint}: "
            f"{len(all_items)}/{total}"
        )

        offset += len(items)

        if offset >= total:
            break

        if len(items) == 0:
            break

    return all_items


# ============================================================
# DATA HELPERS
# ============================================================

def unique_records(records, key_fields):
    """Remove duplicate records using selected fields."""

    unique = {}
    
    for record in records:
        key = tuple(record.get(field) for field in key_fields)

        if key not in unique:
            unique[key] = record

    return list(unique.values())


def collect_openf1_endpoint(endpoint, sessions):
    """Collect one OpenF1 endpoint across all sessions."""

    collected = []

    for index, session in enumerate(sessions, start=1):
        session_key = session.get("session_key")

        if session_key is None:
            continue

        print(
            f"  {endpoint}: session "
            f"{index}/{len(sessions)}"
        )

        records = openf1(
            endpoint,
            {"session_key": session_key}
        )

        collected.extend(records)

    return collected


def derive_teams(drivers):
    """Build a team list from driver records."""

    teams = {}

    for driver in drivers:
        name = driver.get("team_name")

        if not name:
            continue

        teams[name] = {
            "team_name": name,
            "team_colour": driver.get("team_colour")
        }

    return list(teams.values())


def derive_circuits(sessions):
    """Build a circuit list from session metadata."""

    circuits = {}

    for session in sessions:
        name = session.get("circuit_short_name")

        if not name:
            continue

        circuits[name] = {
            "circuit_short_name": name,
            "country_name": session.get("country_name"),
            "country_code": session.get("country_code"),
            "location": session.get("location"),
            "circuit_type": session.get("circuit_type")
        }

    return list(circuits.values())


# ============================================================
# MAIN COLLECTION
# ============================================================

def main():

    print("=" * 55)
    print("             APEXF1 DATA COLLECTOR")
    print("=" * 55)

    print(f"Season: {YEAR}")
    print("Starting collection...\n")

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    data = {
        "metadata": {
            "project": "ApexF1 Data",
            "version": "1.0.0",
            "season": YEAR,
            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "sources": [
                "OpenF1",
                "Jolpica"
            ]
        },

        "drivers": [],
        "teams": [],
        "circuits": [],
        "calendar": [],

        "standings": {
            "drivers": [],
            "constructors": []
        },

        "results": [],
        "qualifying": [],
        "sprints": [],

        "laps": [],
        "stints": [],
        "pitstops": [],
        "weather": [],
        "positions": [],
        "intervals": [],
        "starting_grid": [],

        "telemetry": [],
        "location": [],

        "race_control": [],
        "team_radio": [],
        "overtakes": [],

        "collection_errors": []
    }

    # --------------------------------------------------------
    # 1. GET THE SEASON CALENDAR
    # --------------------------------------------------------

    print("\n[1/6] Downloading season sessions...")

    sessions = openf1(
        "sessions",
        {"year": YEAR}
    )

    if MAX_SESSIONS > 0:
        sessions = sessions[:MAX_SESSIONS]

    data["calendar"] = sessions

    print(f"Found {len(sessions)} sessions.")

    if not sessions:
        print(
            "No sessions returned. "
            "Check the season or API availability."
        )

    # --------------------------------------------------------
    # 2. DRIVER INFORMATION
    # --------------------------------------------------------

    print("\n[2/6] Collecting drivers...")

    drivers = collect_openf1_endpoint(
        "drivers",
        sessions
    )

    data["drivers"] = unique_records(
        drivers,
        ["session_key", "driver_number"]
    )

    data["teams"] = derive_teams(drivers)

    data["circuits"] = derive_circuits(sessions)

    print(f"Drivers: {len(data['drivers'])}")
    print(f"Teams: {len(data['teams'])}")
    print(f"Circuits: {len(data['circuits'])}")

    # --------------------------------------------------------
    # 3. JOLPICA CHAMPIONSHIP DATA
    # --------------------------------------------------------

    print("\n[3/6] Collecting championship information...")

    jolpica_categories = {
        "standings_drivers":
            f"{YEAR}/driverstandings.json",

        "standings_constructors":
            f"{YEAR}/constructorstandings.json",

        "results":
            f"{YEAR}/results.json",

        "qualifying":
            f"{YEAR}/qualifying.json",

        "sprints":
            f"{YEAR}/sprint.json"
    }

    for category, endpoint in jolpica_categories.items():

        print(f"\nDownloading {category}...")

        try:
            records = jolpica(endpoint)

            if category == "standings_drivers":
                data["standings"]["drivers"] = records

            elif category == "standings_constructors":
                data["standings"]["constructors"] = records

            elif category == "results":
                data["results"] = records

            elif category == "qualifying":
                data["qualifying"] = records

            elif category == "sprints":
                data["sprints"] = records

        except Exception as error:
            message = f"{category}: {error}"
            data["collection_errors"].append(message)
            print("  Error:", message)

    # --------------------------------------------------------
    # 4. OPENF1 SESSION DATA
    # --------------------------------------------------------

    print("\n[4/6] Collecting session information...")

    endpoint_mapping = {
        "laps": "laps",
        "stints": "stints",
        "pitstops": "pit",
        "weather": "weather",
        "positions": "position",
        "intervals": "intervals",
        "starting_grid": "starting_grid",
        "race_control": "race_control",
        "team_radio": "team_radio",
        "overtakes": "overtakes"
    }

    for output_key, endpoint in endpoint_mapping.items():

        print(f"\nDownloading {output_key}...")

        try:
            data[output_key] = collect_openf1_endpoint(
                endpoint,
                sessions
            )

            print(
                f"  Collected "
                f"{len(data[output_key])} records."
            )

        except Exception as error:
            message = f"{output_key}: {error}"
            data["collection_errors"].append(message)
            print("  Error:", message)

    # --------------------------------------------------------
    # 5. OPTIONAL TELEMETRY
    # --------------------------------------------------------

    print("\n[5/6] Checking telemetry settings...")

    if TELEMETRY_DRIVER:

        print(
            f"Collecting telemetry for driver "
            f"{TELEMETRY_DRIVER}..."
        )

        for session in sessions:

            session_key = session.get("session_key")

            if session_key is None:
                continue

            # Telemetry is collected for one selected driver.
            # This can still create a very large JSON file.

            car_records = openf1(
                "car_data",
                {
                    "session_key": session_key,
                    "driver_number": TELEMETRY_DRIVER
                }
            )

            location_records = openf1(
                "location",
                {
                    "session_key": session_key,
                    "driver_number": TELEMETRY_DRIVER
                }
            )

            data["telemetry"].extend(car_records)
            data["location"].extend(location_records)

        print(
            f"Telemetry records: "
            f"{len(data['telemetry'])}"
        )

        print(
            f"Location records: "
            f"{len(data['location'])}"
        )

    else:
        print("Telemetry skipped.")
        print(
            "Set APEXF1_TELEMETRY_DRIVER "
            "to collect one driver's data."
        )

    # --------------------------------------------------------
    # 6. EXPORT EVERYTHING
    # --------------------------------------------------------

    print("\n[6/6] Exporting master JSON...")

    data["metadata"]["record_counts"] = {
        "drivers": len(data["drivers"]),
        "teams": len(data["teams"]),
        "circuits": len(data["circuits"]),
        "sessions": len(data["calendar"]),
        "results": len(data["results"]),
        "qualifying": len(data["qualifying"]),
        "sprints": len(data["sprints"]),
        "laps": len(data["laps"]),
        "stints": len(data["stints"]),
        "pitstops": len(data["pitstops"]),
        "weather": len(data["weather"]),
        "positions": len(data["positions"]),
        "intervals": len(data["intervals"]),
        "starting_grid": len(data["starting_grid"]),
        "telemetry": len(data["telemetry"]),
        "location": len(data["location"]),
        "race_control": len(data["race_control"]),
        "team_radio": len(data["team_radio"]),
        "overtakes": len(data["overtakes"])
    }

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False
        )

    file_size = OUTPUT_FILE.stat().st_size / (1024 * 1024)

    print("\n" + "=" * 55)
    print("             APEXF1 COLLECTION COMPLETE")
    print("=" * 55)

    print(f"Output: {OUTPUT_FILE}")
    print(f"File size: {file_size:.2f} MB")
    print(f"Sessions: {len(sessions)}")
    print(
        f"Collection errors: "
        f"{len(data['collection_errors'])}"
    )

    print("\nAll done!")


if __name__ == "__main__":
    main()
