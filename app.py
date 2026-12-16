
import json
import urllib.request
import urllib.error
from datetime import datetime
from io import BytesIO

import pandas as pd
import streamlit as st


# ============================================================
# APEXF1 ANALYTICS
# Version 1.0
# ============================================================

REPOSITORY = "Rk925thepro/ApexF1-Data"
BRANCH = "main"

DATA_URL = (
    f"https://raw.githubusercontent.com/"
    f"{REPOSITORY}/{BRANCH}/data/ApexF1.json"
)

st.set_page_config(
    page_title="ApexF1 Analytics",
    page_icon="🏎️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# DESIGN
# ============================================================

st.markdown("""
<style>
    @import url(
      'https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@400;500;600;700;800&family=Inter:wght@400;500;600;700&display=swap'
    );

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background:
            radial-gradient(
                ellipse at top right,
                #20202b 0%,
                #111116 45%,
                #0b0b0e 100%
            );
        color: #f4f4f5;
    }

    h1, h2, h3 {
        font-family: 'Barlow Condensed', sans-serif !important;
        text-transform: uppercase;
        letter-spacing: 1px;
    }

    .hero {
        background: linear-gradient(
            120deg,
            #24242c,
            #15151c 70%,
            #351416
        );
        border: 1px solid #373740;
        border-left: 5px solid #e10600;
        border-radius: 14px;
        padding: 25px;
        margin-bottom: 22px;
    }

    .hero-title {
        font-family: 'Barlow Condensed', sans-serif;
        font-size: 42px;
        font-weight: 800;
        letter-spacing: 2px;
        color: white;
    }

    .hero-sub {
        color: #b7b7c1;
        font-size: 13px;
        letter-spacing: 2px;
    }

    div[data-testid="stMetric"] {
        background: #191920;
        border: 1px solid #34343d;
        padding: 16px;
        border-radius: 12px;
    }

    div[data-testid="stMetricValue"] {
        color: white;
    }

    div[data-testid="stMetricLabel"] {
        color: #aaaab5;
    }

    section[data-testid="stSidebar"] {
        background: #111116;
        border-right: 1px solid #303039;
    }

    .section-label {
        color: #e10600;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 2px;
        text-transform: uppercase;
    }

    .small-note {
        color: #9999a4;
        font-size: 12px;
    }

    div.stButton > button {
        border-radius: 8px;
        border: 1px solid #484852;
    }

    div.stButton > button:hover {
        border-color: #e10600;
        color: white;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# DATA LOADING
# ============================================================

@st.cache_data(ttl=300, show_spinner=False)
def load_github_data(url):

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "ApexF1-Analytics/1.0",
            "Accept": "application/json"
        }
    )

    with urllib.request.urlopen(
        request,
        timeout=90
    ) as response:

        return json.loads(
            response.read().decode("utf-8")
        )


def records_to_df(records):

    if not isinstance(records, list):
        return pd.DataFrame()

    if not records:
        return pd.DataFrame()

    return pd.json_normalize(records)


def get_df(data, category):

    if category == "standings.drivers":
        records = data.get(
            "standings", {}
        ).get("drivers", [])

    elif category == "standings.constructors":
        records = data.get(
            "standings", {}
        ).get("constructors", [])

    else:
        records = data.get(category, [])

    return records_to_df(records)


def safe_number(series):

    return pd.to_numeric(
        series,
        errors="coerce"
    )


def clean_dataframe(df):

    if df.empty:
        return df

    return df.replace(
        [float("inf"), float("-inf")],
        pd.NA
    )


def available_column(df, options):

    for option in options:
        if option in df.columns:
            return option

    return None


def format_number(value):

    try:
        return f"{int(value):,}"
    except (ValueError, TypeError):
        return "0"


def filter_session(df, selected_session):

    if (
        df.empty
        or selected_session == "All sessions"
        or "session_key" not in df.columns
    ):
        return df

    return df[
        df["session_key"].astype(str)
        == str(selected_session)
    ]


def filter_driver(df, selected_driver):

    if (
        df.empty
        or selected_driver == "All drivers"
        or "driver_number" not in df.columns
    ):
        return df

    return df[
        df["driver_number"].astype(str)
        == str(selected_driver)
    ]


def driver_name_map(data):

    drivers = get_df(data, "drivers")

    if drivers.empty or "driver_number" not in drivers:
        return {}

    number_col = "driver_number"

    name_col = available_column(
        drivers,
        ["full_name", "broadcast_name", "name_acronym", "first_name"]
    )

    if not name_col:
        return {}

    result = {}

    for _, row in drivers.iterrows():

        number = str(row[number_col])
        name = str(row[name_col])

        result[number] = name

    return result


def add_driver_names(df, names):

    if df.empty or "driver_number" not in df.columns:
        return df

    result = df.copy()

    result["driver_name"] = (
        result["driver_number"]
        .astype(str)
        .map(names)
        .fillna("Driver " + result["driver_number"].astype(str))
    )

    return result


def chart_if_possible(df, columns, title):

    valid = [
        col for col in columns
        if col in df.columns
    ]

    if not valid:
        st.info(f"No suitable data available for {title}.")
        return

    chart = df[valid].copy()

    for col in valid:
        chart[col] = safe_number(chart[col])

    chart = chart.dropna(how="all")

    if chart.empty:
        st.info(f"No usable numerical data for {title}.")
    else:
        st.line_chart(chart)


# ============================================================
# LOAD DATA SOURCE
# ============================================================

st.sidebar.markdown("## 🏎️ APEXF1")
st.sidebar.caption("MOTORSPORT DATA PLATFORM")

source = st.sidebar.radio(
    "Data source",
    ["GitHub repository", "Upload JSON"]
)

data = None

if source == "GitHub repository":

    st.sidebar.caption(
        "Connected to the public ApexF1 repository."
    )

    st.sidebar.code(
        "Rk925thepro/ApexF1-Data",
        language=None
    )

    if st.sidebar.button(
        "↻ Refresh GitHub data",
        use_container_width=True
    ):
        load_github_data.clear()
        st.rerun()

    try:

        with st.spinner("Loading ApexF1 data..."):
            data = load_github_data(DATA_URL)

    except urllib.error.HTTPError as error:

        st.error(
            f"GitHub returned HTTP {error.code}. "
            "Check that data/ApexF1.json exists "
            "on the main branch."
        )

    except Exception as error:

        st.error(f"Could not load dataset: {error}")


else:

    uploaded = st.sidebar.file_uploader(
        "Upload ApexF1.json",
        type=["json"]
    )

    if uploaded:

        try:
            data = json.loads(
                uploaded.getvalue().decode("utf-8")
            )

        except Exception as error:
            st.error(f"Invalid JSON file: {error}")


if not isinstance(data, dict):

    st.warning(
        "ApexF1 data has not loaded yet. "
        "Check your GitHub file or upload a JSON dataset."
    )

    st.stop()


metadata = data.get("metadata", {})

names = driver_name_map(data)


# ============================================================
# GLOBAL FILTERS
# ============================================================

calendar = get_df(data, "calendar")

session_labels = {
    "All sessions": "All sessions"
}

if not calendar.empty:

    for _, row in calendar.iterrows():

        key = row.get("session_key")

        if pd.isna(key):
            continue

        key = str(key)

        meeting = row.get(
            "meeting_name",
            "Unknown Grand Prix"
        )

        session_name = row.get(
            "session_name",
            "Unknown session"
        )

        session_labels[key] = (
            f"{meeting} — {session_name}"
        )


st.sidebar.markdown("---")
st.sidebar.markdown("### DATA FILTERS")

session_options = list(session_labels.keys())

selected_session = st.sidebar.selectbox(
    "Grand Prix session",
    session_options,
    format_func=lambda key: session_labels[key]
)

driver_options = ["All drivers"] + sorted(
    names.keys(),
    key=lambda number: int(number)
    if number.isdigit()
    else number
)

selected_driver = st.sidebar.selectbox(
    "Driver",
    driver_options,
    format_func=lambda number:
        "All drivers"
        if number == "All drivers"
        else f"{names.get(number, 'Driver ' + number)} ({number})"
)


# ============================================================
# HEADER
# ============================================================

latest_gp = metadata.get(
    "latest_grand_prix", {}
)

latest_name = latest_gp.get(
    "meeting_name",
    "ApexF1 Data"
)

season = metadata.get(
    "season",
    "Unknown"
)

version = metadata.get(
    "version",
    "Unknown"
)

st.markdown(
    f"""
    <div class="hero">
        <div class="hero-sub">
            FORMULA 1 • DATA INTELLIGENCE
        </div>
        <div class="hero-title">
            APEXF1 ANALYTICS
        </div>
        <div style="color:#dddddf;font-size:15px;">
            Season {season} &nbsp; | &nbsp;
            {latest_name}
        </div>
        <div class="hero-sub" style="margin-top:12px;">
            DATA ENGINE VERSION {version}
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


# ============================================================
# NAVIGATION
# ============================================================

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Overview",
        "Drivers",
        "Lap Analysis",
        "Pit Stops & Stints",
        "Weather",
        "Positions",
        "Team Radio",
        "Overtakes",
        "Data Explorer",
        "Exports"
    ]
)


# ============================================================
# DATA OVERVIEW HELPERS
# ============================================================

def category_count(category):

    df = get_df(data, category)

    return len(df)


def get_filtered(category):

    df = get_df(data, category)

    df = filter_session(
        df,
        selected_session
    )

    df = filter_driver(
        df,
        selected_driver
    )

    return clean_dataframe(df)


# ============================================================
# OVERVIEW
# ============================================================

if page == "Overview":

    st.markdown("## SEASON OVERVIEW")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Drivers",
        format_number(category_count("drivers"))
    )

    c2.metric(
        "Sessions",
        format_number(category_count("calendar"))
    )

    c3.metric(
        "Lap records",
        format_number(category_count("laps"))
    )

    c4.metric(
        "Pit stop records",
        format_number(category_count("pitstops"))
    )

    st.markdown("---")

    st.markdown("### DATASET CONTENTS")

    categories = [
        "drivers",
        "teams",
        "circuits",
        "calendar",
        "results",
        "qualifying",
        "sprints",
        "laps",
        "stints",
        "pitstops",
        "weather",
        "positions",
        "intervals",
        "starting_grid",
        "race_control",
        "team_radio",
        "overtakes",
        "telemetry",
        "location"
    ]

    overview_rows = []

    for category in categories:

        count = category_count(category)

        overview_rows.append({
            "Category": category.replace("_", " ").title(),
            "Records": count,
            "Status": "Available" if count else "No data"
        })

    overview_df = pd.DataFrame(overview_rows)

    st.dataframe(
        overview_df,
        use_container_width=True,
        hide_index=True
    )

    st.markdown("### COLLECTION STATUS")

    states = data.get(
        "collection_state", {}
    ).get("sessions", {})

    if states:

        total = len(states)

        complete = sum(
            1 for state in states.values()
            if state.get("complete")
        )

        progress = (
            complete / total
            if total
            else 0
        )

        p1, p2, p3 = st.columns(3)

        p1.metric("Tracked sessions", total)
        p2.metric("Complete sessions", complete)
        p3.metric("Completion", f"{progress:.0%}")

        st.progress(progress)

    else:

        st.info(
            "No incremental collection registry found. "
            "This may be an older dataset."
        )

    st.markdown("### DATASET METADATA")

    st.json(metadata)


# ============================================================
# DRIVERS
# ============================================================

elif page == "Drivers":

    st.markdown("## DRIVER ANALYTICS")

    drivers = get_filtered("drivers")

    drivers = add_driver_names(
        drivers,
        names
    )

    laps = get_filtered("laps")

    laps = add_driver_names(
        laps,
        names
    )

    if drivers.empty:

        st.warning("No driver data available.")

    else:

        st.markdown("### DRIVER DIRECTORY")

        st.dataframe(
            drivers,
            use_container_width=True,
            hide_index=True
        )

    if not laps.empty:

        duration_col = available_column(
            laps,
            ["lap_duration", "duration"]
        )

        if duration_col:

            laps[duration_col] = safe_number(
                laps[duration_col]
            )

            summary = (
                laps.dropna(subset=[duration_col])
                .groupby("driver_name")[duration_col]
                .agg(
                    Laps="count",
                    Average="mean",
                    Fastest="min"
                )
                .reset_index()
            )

            st.markdown("### LAP PERFORMANCE")

            st.dataframe(
                summary.sort_values("Fastest"),
                use_container_width=True,
                hide_index=True
            )

            st.markdown("### FASTEST DRIVER LAPS")

            st.bar_chart(
                summary.set_index("driver_name")["Fastest"]
                .sort_values()
            )

    else:

        st.info(
            "Lap performance will appear when lap records are available."
        )


# ============================================================
# LAP ANALYSIS
# ============================================================

elif page == "Lap Analysis":

    st.markdown("## LAP TIME ANALYSIS")

    laps = get_filtered("laps")

    laps = add_driver_names(
        laps,
        names
    )

    if laps.empty:

        st.warning("No lap data available for these filters.")

    else:

        duration_col = available_column(
            laps,
            ["lap_duration", "duration"]
        )

        lap_number_col = available_column(
            laps,
            ["lap_number"]
        )

        if duration_col:

            laps[duration_col] = safe_number(
                laps[duration_col]
            )

            valid_laps = laps.dropna(
                subset=[duration_col]
            )

            a, b, c = st.columns(3)

            a.metric(
                "Recorded laps",
                format_number(len(valid_laps))
            )

            b.metric(
                "Average lap",
                f"{valid_laps[duration_col].mean():.3f}s"
            )

            c.metric(
                "Fastest lap",
                f"{valid_laps[duration_col].min():.3f}s"
            )

            if lap_number_col:

                st.markdown("### LAP TIME BY DRIVER")

                chart_data = valid_laps.copy()

                chart_data[lap_number_col] = safe_number(
                    chart_data[lap_number_col]
                )

                if "driver_name" in chart_data.columns:

                    pivot = chart_data.pivot_table(
                        index=lap_number_col,
                        columns="driver_name",
                        values=duration_col,
                        aggfunc="mean"
                    )

                    st.line_chart(
                        pivot.sort_index(),
                        use_container_width=True
                    )

            st.markdown("### LAP RECORDS")

            st.dataframe(
                valid_laps,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.dataframe(
                laps,
                use_container_width=True,
                hide_index=True
            )


# ============================================================
# PIT STOPS & STINTS
# ============================================================

elif page == "Pit Stops & Stints":

    st.markdown("## STRATEGY ANALYTICS")

    pit_tab, stint_tab = st.tabs(
        ["PIT STOPS", "STINTS"]
    )

    with pit_tab:

        pits = get_filtered("pitstops")

        pits = add_driver_names(
            pits,
            names
        )

        if pits.empty:

            st.info("No pit-stop data available.")

        else:

            st.metric(
                "Pit stop records",
                format_number(len(pits))
            )

            duration_col = available_column(
                pits,
                ["pit_duration", "duration"]
            )

            if duration_col:

                pits[duration_col] = safe_number(
                    pits[duration_col]
                )

                st.markdown("### PIT STOP DURATION")

                if "driver_name" in pits.columns:

                    summary = (
                        pits.groupby("driver_name")[duration_col]
                        .mean()
                        .dropna()
                        .sort_values()
                    )

                    st.bar_chart(summary)

            st.dataframe(
                pits,
                use_container_width=True,
                hide_index=True
            )

    with stint_tab:

        stints = get_filtered("stints")

        stints = add_driver_names(
            stints,
            names
        )

        if stints.empty:

            st.info("No stint data available.")

        else:

            st.metric(
                "Stint records",
                format_number(len(stints))
            )

            compound_col = available_column(
                stints,
                ["compound"]
            )

            if compound_col:

                st.markdown("### TYRE COMPOUNDS")

                compound_counts = (
                    stints[compound_col]
                    .fillna("Unknown")
                    .value_counts()
                )

                st.bar_chart(compound_counts)

            st.dataframe(
                stints,
                use_container_width=True,
                hide_index=True
            )


# ============================================================
# WEATHER
# ============================================================

elif page == "Weather":

    st.markdown("## TRACK WEATHER")

    weather = get_filtered("weather")

    if weather.empty:

        st.warning("No weather records available.")

    else:

        st.metric(
            "Weather records",
            format_number(len(weather))
        )

        weather_fields = [
            "air_temperature",
            "track_temperature",
            "humidity",
            "pressure",
            "wind_speed",
            "wind_direction",
            "rainfall"
        ]

        numeric_fields = [
            col for col in weather_fields
            if col in weather.columns
        ]

        if numeric_fields:

            chart = weather.copy()

            for col in numeric_fields:
                chart[col] = safe_number(chart[col])

            date_col = available_column(
                chart,
                ["date"]
            )

            if date_col:

                chart[date_col] = pd.to_datetime(
                    chart[date_col],
                    errors="coerce",
                    utc=True
                )

                chart = chart.sort_values(date_col)

                chart = chart.set_index(date_col)

            st.markdown("### WEATHER CONDITIONS")

            st.line_chart(
                chart[numeric_fields],
                use_container_width=True
            )

        st.dataframe(
            weather,
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# POSITIONS
# ============================================================

elif page == "Positions":

    st.markdown("## TRACK POSITION ANALYSIS")

    positions = get_filtered("positions")

    positions = add_driver_names(
        positions,
        names
    )

    if positions.empty:

        st.warning("No position records available.")

    else:

        st.metric(
            "Position records",
            format_number(len(positions))
        )

        date_col = available_column(
            positions,
            ["date"]
        )

        position_col = available_column(
            positions,
            ["position"]
        )

        if date_col and position_col:

            chart = positions.copy()

            chart[date_col] = pd.to_datetime(
                chart[date_col],
                errors="coerce",
                utc=True
            )

            chart[position_col] = safe_number(
                chart[position_col]
            )

            if "driver_name" in chart.columns:

                pivot = chart.pivot_table(
                    index=date_col,
                    columns="driver_name",
                    values=position_col,
                    aggfunc="last"
                )

                st.markdown("### POSITION PROGRESSION")

                st.line_chart(
                    pivot.sort_index(),
                    use_container_width=True
                )

        st.dataframe(
            positions,
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# TEAM RADIO
# ============================================================

elif page == "Team Radio":

    st.markdown("## TEAM RADIO EXPLORER")

    radio = get_filtered("team_radio")

    radio = add_driver_names(
        radio,
        names
    )

    if radio.empty:

        st.info(
            "No team radio metadata is available in this dataset."
        )

    else:

        st.metric(
            "Radio records",
            format_number(len(radio))
        )

        st.caption(
            "OpenF1 radio records may contain audio URLs "
            "or metadata rather than transcribed speech."
        )

        search = st.text_input(
            "Search radio metadata"
        )

        if search:

            mask = radio.astype(str).apply(
                lambda column: column.str.contains(
                    search,
                    case=False,
                    na=False
                )
            ).any(axis=1)

            radio = radio[mask]

        st.dataframe(
            radio,
            use_container_width=True,
            hide_index=True
        )

        audio_col = available_column(
            radio,
            ["recording_url", "audio_url"]
        )

        if audio_col:

            st.markdown("### AVAILABLE RECORDINGS")

            for _, row in radio.head(30).iterrows():

                url = row.get(audio_col)

                if isinstance(url, str) and url.startswith("https://"):

                    label = row.get(
                        "driver_name",
                        "Radio recording"
                    )

                    st.markdown(
                        f"- [{label}]({url})"
                    )


# ============================================================
# OVERTAKES
# ============================================================

elif page == "Overtakes":

    st.markdown("## OVERTAKE ANALYTICS")

    overtakes = get_filtered("overtakes")

    overtakes = add_driver_names(
        overtakes,
        names
    )

    if overtakes.empty:

        st.warning("No overtake records available.")

    else:

        st.metric(
            "Recorded overtakes",
            format_number(len(overtakes))
        )

        if "driver_name" in overtakes.columns:

            st.markdown("### OVERTAKES BY DRIVER")

            st.bar_chart(
                overtakes["driver_name"]
                .value_counts()
            )

        st.dataframe(
            overtakes,
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# DATA EXPLORER
# ============================================================

elif page == "Data Explorer":

    st.markdown("## RAW DATA EXPLORER")

    categories = [
        "drivers",
        "teams",
        "circuits",
        "calendar",
        "results",
        "qualifying",
        "sprints",
        "laps",
        "stints",
        "pitstops",
        "weather",
        "positions",
        "intervals",
        "starting_grid",
        "race_control",
        "team_radio",
        "overtakes",
        "telemetry",
        "location",
        "standings.drivers",
        "standings.constructors"
    ]

    category = st.selectbox(
        "Choose a data category",
        categories
    )

    df = get_filtered(category)

    st.write(
        f"Records available: **{len(df):,}**"
    )

    if not df.empty:

        search = st.text_input(
            "Search across all columns"
        )

        if search:

            mask = df.astype(str).apply(
                lambda column: column.str.contains(
                    search,
                    case=False,
                    na=False
                )
            ).any(axis=1)

            df = df[mask]

        st.dataframe(
            df.head(5000),
            use_container_width=True,
            hide_index=True
        )

        if len(df) > 5000:

            st.caption(
                "Showing the first 5,000 matching records."
            )

    else:

        st.info(
            "This category is currently empty."
        )


# ============================================================
# EXPORTS
# ============================================================

elif page == "Exports":

    st.markdown("## DATA EXPORT CENTER")

    categories = [
        "drivers",
        "teams",
        "circuits",
        "calendar",
        "results",
        "qualifying",
        "sprints",
        "laps",
        "stints",
        "pitstops",
        "weather",
        "positions",
        "intervals",
        "starting_grid",
        "race_control",
        "team_radio",
        "overtakes",
        "telemetry",
        "location",
        "standings.drivers",
        "standings.constructors"
    ]

    category = st.selectbox(
        "Select export category",
        categories
    )

    df = get_filtered(category)

    st.write(
        f"Records ready to export: **{len(df):,}**"
    )

    if not df.empty:

        csv_data = df.to_csv(
            index=False
        ).encode("utf-8")

        json_data = json.dumps(
            df.to_dict(orient="records"),
            indent=2,
            ensure_ascii=False,
            default=str
        ).encode("utf-8")

        left, right = st.columns(2)

        with left:

            st.download_button(
                "⬇ Download CSV",
                data=csv_data,
                file_name=f"apexf1_{category.replace('.', '_')}.csv",
                mime="text/csv",
                use_container_width=True
            )

        with right:

            st.download_button(
                "⬇ Download JSON",
                data=json_data,
                file_name=f"apexf1_{category.replace('.', '_')}.json",
                mime="application/json",
                use_container_width=True
            )

    else:

        st.info(
            "There are no records in this category to export."
        )

    st.markdown("---")

    st.markdown("### COMPLETE DATASET")

    full_json = json.dumps(
        data,
        indent=2,
        ensure_ascii=False,
        default=str
    ).encode("utf-8")

    st.download_button(
        "⬇ Download complete ApexF1 dataset",
        data=full_json,
        file_name="ApexF1.json",
        mime="application/json",
        use_container_width=True
    )


# ============================================================
# FOOTER
# ============================================================

st.markdown("---")

st.markdown(
    """
    <div style="
        text-align:center;
        color:#888894;
        padding:15px;
        font-size:12px;
    ">
        <strong style="color:#e10600;">
            APEXF1 ANALYTICS
        </strong>
        <br>
        Independent Formula 1 data project
        <br>
        Powered by OpenF1 and Jolpica data
    </div>
    """,
    unsafe_allow_html=True
)
