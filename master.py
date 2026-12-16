
"""
ApexF1 Data v2.0
Incremental OpenF1 collector.

- Finds the latest completed Grand Prix.
- Collects only sessions belonging to that GP.
- Skips successfully collected endpoints.
- Saves after every endpoint.
- Preserves historical data.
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

OUTPUT_FILE = Path("data/ApexF1.json")

REQUEST_DELAY = 0.4
REQUEST_TIMEOUT = 45

TELEMETRY_DRIVER = os.getenv("APEXF1_TELEMETRY_DRIVER")


# Each output category maps to its OpenF1 endpoint.
ENDPOINTS = {
    "drivers": "drivers",
    "laps": "laps",
    "stints": "stints",
    "pitstops": "pit",
    "weather": "weather",
    "positions": "position",
    "intervals": "intervals",
    "starting_grid": "starting_grid",
    "race_control": "race_control",
    "team_radio": "team_radio",
    "overtakes": "overtakes",
}


TELEMETRY_ENDPOINTS = {
    "telemetry": "car_data",
    "location": "location",
}


# ============================================================
# GENERAL HELPERS
# ============================================================

def now():
    return datetime.now(timezone.utc)


def parse_date(value):
    if not value:
        return None

    try:
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except (ValueError, TypeError):
        return None


def load_data():
    """Load existing data instead of replacing it."""

    if OUTPUT_FILE.exists():
        try:
            with OUTPUT_FILE.open(
                "r",
                encoding="utf-8"
            ) as file:
                data = json.load(file)

            print("Loaded existing ApexF1 dataset.")

        except (json.JSONDecodeError, OSError) as error:
            raise RuntimeError(
                f"Existing dataset could not be loaded: {error}"
            )

    else:
        print("Creating new ApexF1 dataset.")

        data = {}

    # Ensure all expected categories exist.
    defaults = {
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
        "collection_errors": [],
    }

    for key, value in defaults.items():
        if key not in data:
            data[key] = value

    if not isinstance(data.get("metadata"), dict):
        data["metadata"] = {}

    if not isinstance(data.get("collection_state"), dict):
        data["collection_state"] = {}

    if not isinstance(data["collection_state"].get("sessions"), dict):
        data["collection_state"]["sessions"] = {}

    return data


def save_data(data):
    """Safely write the dataset using an atomic replacement."""

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    data["metadata"]["generated_at"] = now().isoformat()

    temporary_file = OUTPUT_FILE.with_suffix(".tmp")

    with temporary_file.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False
        )

    temporary_file.replace(OUTPUT_FILE)


# ============================================================
# API REQUESTS
# ============================================================

def get_json(url, retries=3):

    headers = {
        "User-Agent": "ApexF1-Data/2.0",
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
                timeout=REQUEST_TIMEOUT
            ) as response:

                return json.loads(
                    response.read().decode("utf-8")
                )

        except urllib.error.HTTPError as error:

            print(
                f"HTTP error {error.code}: {url}"
            )

            if error.code == 429:
                wait = 10 * (attempt + 1)
            else:
                wait = 2 ** attempt

            if attempt < retries - 1:
                time.sleep(wait)

        except (
            urllib.error.URLError,
            TimeoutError,
            json.JSONDecodeError
        ) as error:

            print(f"Request failed: {error}")

            if attempt < retries - 1:
                time.sleep(2 ** attempt)

    return None


def openf1(endpoint, params=None):

    params = params or {}

    query = urllib.parse.urlencode(params)

    url = f"{OPENF1_BASE}/{endpoint}"

    if query:
        url += "?" + query

    time.sleep(REQUEST_DELAY)

    result = get_json(url)

    if not isinstance(result, list):
        return None

    return result


# ============================================================
# DATA MERGING
# ============================================================

def record_key(record, category):
    """Create stable keys to avoid duplicate records."""

    if category == "drivers":
        return (
            str(record.get("session_key")),
            str(record.get("driver_number"))
        )

    return json.dumps(
        record,
        sort_keys=True,
        ensure_ascii=False
    )


def merge_records(existing, new_records, category):

    if not isinstance(existing, list):
        existing = []

    records = {}

    for record in existing + new_records:

        if not isinstance(record, dict):
            continue

        key = record_key(record, category)
        records[key] = record

    return list(records.values())


# ============================================================
# GRAND PRIX DETECTION
# ============================================================

def get_latest_completed_gp(sessions):

    current_time = now()

    completed_races = []

    for session in sessions:

        if session.get("session_name") != "Race":
            continue

        end_time = parse_date(
            session.get("date_end")
        )

        if end_time and end_time <= current_time:
            completed_races.append(session)

    if not completed_races:
        return None, []

    # Find the most recently completed race.
    latest_race = max(
        completed_races,
        key=lambda item: parse_date(item["date_end"])
    )

    meeting_key = latest_race.get("meeting_key")

    if meeting_key is None:
        return None, []

    # Include every session from that same Grand Prix.
    gp_sessions = [
        session
        for session in sessions
        if session.get("meeting_key") == meeting_key
    ]

    gp_sessions.sort(
        key=lambda item: item.get("date_start", "")
    )

    return latest_race, gp_sessions


# ============================================================
# SESSION COLLECTION
# ============================================================

def get_session_state(data, session_key):

    sessions = data["collection_state"]["sessions"]

    if session_key not in sessions:
        sessions[session_key] = {
            "endpoints": {},
            "complete": False,
        }

    return sessions[session_key]


def collect_endpoint(
    data,
    session,
    output_category,
    api_endpoint
):

    session_key = str(session["session_key"])

    state = get_session_state(
        data,
        session_key
    )

    # Skip successful previous collections.
    if state["endpoints"].get(output_category) is True:

        print(f"    Skipping {output_category}: already collected.")
        return True

    print(f"    Collecting {output_category}...")

    records = openf1(
        api_endpoint,
        {"session_key": session["session_key"]}
    )

    if records is None:

        message = (
            f"{output_category} failed for "
            f"session {session_key}"
        )

        print("    ERROR:", message)

        data["collection_errors"].append({
            "session_key": session_key,
            "category": output_category,
            "message": message,
            "timestamp": now().isoformat(),
        })

        save_data(data)

        return False

    data[output_category] = merge_records(
        data[output_category],
        records,
        output_category
    )

    # Only mark successful responses as collected.
    state["endpoints"][output_category] = True
    state["last_updated"] = now().isoformat()

    save_data(data)

    print(f"    Saved {len(records)} records.")

    return True


def collect_telemetry(data, session):

    if not TELEMETRY_DRIVER:
        return

    session_key = str(session["session_key"])

    for category, endpoint in TELEMETRY_ENDPOINTS.items():

        state = get_session_state(
            data,
            session_key
        )

        if state["endpoints"].get(category) is True:
            continue

        print(f"    Collecting {category}...")

        records = openf1(
            endpoint,
            {
                "session_key": session["session_key"],
                "driver_number": TELEMETRY_DRIVER
            }
        )

        if records is None:
            print(f"    Failed to collect {category}.")
            continue

        data[category] = merge_records(
            data[category],
            records,
            category
        )

        state["endpoints"][category] = True

        save_data(data)


# ============================================================
# DERIVED DATA
# ============================================================

def update_derived_data(data, sessions):

    drivers = data["drivers"]

    teams = {}

    for driver in drivers:

        name = driver.get("team_name")

        if name:
            teams[name] = {
                "team_name": name,
                "team_colour": driver.get("team_colour")
            }

    data["teams"] = list(teams.values())

    circuits = {}

    for session in sessions:

        name = session.get("circuit_short_name")

        if name:
            circuits[name] = {
                "circuit_short_name": name,
                "country_name": session.get("country_name"),
                "country_code": session.get("country_code"),
                "location": session.get("location"),
                "circuit_type": session.get("circuit_type")
            }

    data["circuits"] = list(circuits.values())


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 55)
    print("          APEXF1 DATA v2.0")
    print("        INCREMENTAL COLLECTOR")
    print("=" * 55)

    data = load_data()

    data["metadata"].update({
        "project": "ApexF1 Data",
        "version": "2.0.0",
        "season": YEAR,
        "sources": ["OpenF1", "Jolpica"]
    })

    print("\nChecking season calendar...")

    sessions = openf1(
        "sessions",
        {"year": YEAR}
    )

    if sessions is None:
        raise RuntimeError(
            "Could not retrieve the season calendar."
        )

    data["calendar"] = sessions

    print(f"Found {len(sessions)} season sessions.")

    latest_race, gp_sessions = get_latest_completed_gp(
        sessions
    )

    if not latest_race:

        print(
            "\nNo completed Grand Prix found."
        )

        save_data(data)
        return

    meeting_name = latest_race.get(
        "meeting_name",
        "Unknown Grand Prix"
    )

    print("\nLatest completed Grand Prix:")
    print(f"  {meeting_name}")

    print(f"  Sessions: {len(gp_sessions)}")

    data["metadata"]["latest_grand_prix"] = {
        "meeting_key": latest_race["meeting_key"],
        "meeting_name": meeting_name,
        "race_date": latest_race.get("date_end"),
    }

    # --------------------------------------------------------
    # COLLECT EACH SESSION
    # --------------------------------------------------------

    for index, session in enumerate(
        gp_sessions,
        start=1
    ):

        session_key = session.get("session_key")

        if session_key is None:
            continue

        session_name = session.get(
            "session_name",
            "Unknown session"
        )

        print("\n" + "-" * 50)

        print(
            f"SESSION {index}/{len(gp_sessions)}: "
            f"{session_name}"
        )

        print(f"Session key: {session_key}")

        state = get_session_state(
            data,
            str(session_key)
        )

        for output_category, api_endpoint in ENDPOINTS.items():

            collect_endpoint(
                data,
                session,
                output_category,
                api_endpoint
            )

        collect_telemetry(data, session)

        # A session is complete only if all required
        # non-telemetry endpoints succeeded.
        state["complete"] = all(
            state["endpoints"].get(category) is True
            for category in ENDPOINTS
        )

        state["last_checked"] = now().isoformat()

        save_data(data)

    # --------------------------------------------------------
    # FINAL UPDATE
    # --------------------------------------------------------

    update_derived_data(
        data,
        gp_sessions
    )

    data["metadata"]["record_counts"] = {
        key: len(value)
        for key, value in data.items()
        if isinstance(value, list)
    }

    save_data(data)

    complete_sessions = sum(
        1
        for state in data["collection_state"]["sessions"].values()
        if state.get("complete")
    )

    print("\n" + "=" * 55)
    print("       APEXF1 DATA COLLECTION COMPLETE")
    print("=" * 55)

    print(f"Grand Prix: {meeting_name}")
    print(f"Sessions processed: {len(gp_sessions)}")
    print(f"Completed sessions in registry: {complete_sessions}")
    print(f"Output: {OUTPUT_FILE}")

    print("\nApexF1 v2.0 finished!")


if __name__ == "__main__":
    main()
