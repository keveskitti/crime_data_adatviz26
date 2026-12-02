import json
import os
import urllib.request

from dash import Dash, Input, Output, State, callback, ctx, dash_table, dcc, html
import dash_bootstrap_components as dbc
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# konstansok, színek, hierarchia stb

unsolved_color_scale = [
    [0.0, "#F29B88"],   
    [0.35, "#E04F45"],  
    [0.7, "#B81D24"],   
    [1.0, "#FF1E42"],   
]

clearance_color_scale = [
    [0.0, "#B81D24"],
    [0.35, "#E65100"],
    [0.6, "#F39C12"],
    [0.75, "#0288D1"],
    [1.0, "#00E5FF"],
]

COLOR_UNSOLVED = "#B81D24"
COLOR_CLEARED = "#2E7D32"
COLOR_NEUTRAL = "#00B4D8"
COLOR_LINE_RATE = "#00E5FF"
COLOR_LINE_BENCH = "#FFB300"

DARK_BG = "#0b0f17"
CARD_BG = "#131924"
SIDEBAR_BG = "#10151f"
BORDER_COLOR = "#263042"
TEXT_MUTED = "#8b98a9"

us_hierarchy = {
    "Northeast": {
        "Connecticut": "CT", "Maine": "ME", "Massachusetts": "MA", "New Hampshire": "NH",
        "Rhode Island": "RI", "Vermont": "VT", "New Jersey": "NJ", "New York": "NY", "Pennsylvania": "PA",
    },
    "Midwest": {
        "Illinois": "IL", "Indiana": "IN", "Michigan": "MI", "Ohio": "OH", "Wisconsin": "WI",
        "Iowa": "IA", "Kansas": "KS", "Minnesota": "MN", "Missouri": "MO", "Nebraska": "NE",
        "North Dakota": "ND", "South Dakota": "SD",
    },
    "South": {
        "Delaware": "DE", "Florida": "FL", "Georgia": "GA", "Maryland": "MD", "North Carolina": "NC",
        "South Carolina": "SC", "Virginia": "VA", "District of Columbia": "DC", "West Virginia": "WV",
        "Alabama": "AL", "Kentucky": "KY", "Mississippi": "MS", "Tennessee": "TN", "Arkansas": "AR",
        "Louisiana": "LA", "Oklahoma": "OK", "Texas": "TX",
    },
    "West": {
        "Arizona": "AZ", "Colorado": "CO", "Idaho": "ID", "Montana": "MT", "Nevada": "NV",
        "New Mexico": "NM", "Utah": "UT", "Wyoming": "WY", "Alaska": "AK", "California": "CA",
        "Hawaii": "HI", "Oregon": "OR", "Washington": "WA",
    },
}

state_to_code = {s: c for reg in us_hierarchy.values() for s, c in reg.items()}
code_to_state = {c: s for s, c in state_to_code.items()}
state_to_region = {s: reg for reg, states in us_hierarchy.items() for s in states}

fips_to_state_code = {
    "01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA", "08": "CO",
    "09": "CT", "10": "DE", "11": "DC", "12": "FL", "13": "GA", "15": "HI",
    "16": "ID", "17": "IL", "18": "IN", "19": "IA", "20": "KS", "21": "KY",
    "22": "LA", "23": "ME", "24": "MD", "25": "MA", "26": "MI", "27": "MN",
    "28": "MS", "29": "MO", "30": "MT", "31": "NE", "32": "NV", "33": "NH",
    "34": "NJ", "35": "NM", "36": "NY", "37": "NC", "38": "ND", "39": "OH",
    "40": "OK", "41": "OR", "42": "PA", "44": "RI", "45": "SC", "46": "SD",
    "47": "TN", "48": "TX", "49": "UT", "50": "VT", "51": "VA", "53": "WA",
    "54": "WV", "55": "WI", "56": "WY", "72": "PR",
}

population_seat_overrides = {
    ("CA", "san bernardino"): (34.1083, -117.2898),
    ("CA", "riverside"): (33.9806, -117.3755),
    ("CA", "kern"): (35.3733, -119.0187),
    ("CA", "los angeles"): (34.0522, -118.2437),
    ("CA", "orange"): (33.7455, -117.8677),
    ("CA", "san diego"): (32.7157, -117.1611),
    ("CA", "fresno"): (36.7468, -119.7726),
    ("CA", "clark"): (36.1699, -115.1398),
    ("AZ", "maricopa"): (33.4484, -112.0740),
    ("AZ", "pima"): (32.2226, -110.9747),
    ("IL", "cook"): (41.8781, -87.6298),
    ("TX", "harris"): (29.7604, -95.3698),
    ("TX", "dallas"): (32.7767, -96.7970),
    ("FL", "miami-dade"): (25.7617, -80.1918),
    ("CT", "hartford"): (41.7658, -72.6734),
    ("CT", "new haven"): (41.3083, -72.9279),
    ("CT", "fairfield"): (41.1792, -73.1894),
    ("SC", "aiken"): (33.5604, -81.7196),
    ("SC", "richland"): (34.0007, -81.0348),
    ("SC", "charleston"): (32.7765, -79.9311),
}

map_cameras = {
    "USA (Összes Régió)": {"lat": 39.5, "lon": -98.35, "zoom": 3.0},
    "Northeast": {"lat": 43.0, "lon": -74.0, "zoom": 4.1},
    "Midwest": {"lat": 43.0, "lon": -89.5, "zoom": 3.7},
    "South": {"lat": 33.5, "lon": -89.0, "zoom": 3.7},
    "West": {"lat": 40.0, "lon": -114.5, "zoom": 3.3},
    "Alabama": {"lat": 32.8, "lon": -86.8, "zoom": 5.5},
    "Alaska": {"lat": 63.3, "lon": -152.4, "zoom": 2.8},
    "Arizona": {"lat": 34.0, "lon": -111.1, "zoom": 5.2},
    "Arkansas": {"lat": 35.0, "lon": -92.4, "zoom": 5.6},
    "California": {"lat": 36.8, "lon": -119.4, "zoom": 4.5},
    "Colorado": {"lat": 39.5, "lon": -105.8, "zoom": 5.4},
    "Connecticut": {"lat": 41.6, "lon": -72.7, "zoom": 7.0},
    "Delaware": {"lat": 39.0, "lon": -75.5, "zoom": 7.0},
    "Florida": {"lat": 27.8, "lon": -81.5, "zoom": 5.2},
    "Georgia": {"lat": 32.2, "lon": -82.9, "zoom": 5.4},
    "Hawaii": {"lat": 20.8, "lon": -156.3, "zoom": 5.7},
    "Idaho": {"lat": 44.1, "lon": -114.7, "zoom": 4.9},
    "Illinois": {"lat": 40.6, "lon": -89.4, "zoom": 5.2},
    "Indiana": {"lat": 40.3, "lon": -86.1, "zoom": 5.6},
    "Iowa": {"lat": 41.9, "lon": -93.1, "zoom": 5.5},
    "Kansas": {"lat": 39.0, "lon": -98.5, "zoom": 5.3},
    "Kentucky": {"lat": 37.8, "lon": -84.3, "zoom": 5.5},
    "Louisiana": {"lat": 31.0, "lon": -92.0, "zoom": 5.5},
    "Maine": {"lat": 45.3, "lon": -69.4, "zoom": 5.3},
    "Maryland": {"lat": 39.0, "lon": -76.6, "zoom": 6.4},
    "Massachusetts": {"lat": 42.4, "lon": -71.4, "zoom": 6.7},
    "Michigan": {"lat": 44.3, "lon": -85.6, "zoom": 5.0},
    "Minnesota": {"lat": 46.7, "lon": -94.7, "zoom": 4.9},
    "Mississippi": {"lat": 32.4, "lon": -89.4, "zoom": 5.4},
    "Missouri": {"lat": 38.0, "lon": -91.8, "zoom": 5.3},
    "Montana": {"lat": 46.9, "lon": -110.4, "zoom": 4.8},
    "Nebraska": {"lat": 41.5, "lon": -99.9, "zoom": 5.3},
    "Nevada": {"lat": 38.8, "lon": -116.4, "zoom": 4.9},
    "New Hampshire": {"lat": 43.2, "lon": -71.6, "zoom": 6.2},
    "New Jersey": {"lat": 40.1, "lon": -74.4, "zoom": 6.4},
    "New Mexico": {"lat": 34.5, "lon": -105.9, "zoom": 5.1},
    "New York": {"lat": 43.3, "lon": -74.2, "zoom": 5.1},
    "North Carolina": {"lat": 35.8, "lon": -79.0, "zoom": 5.3},
    "North Dakota": {"lat": 47.6, "lon": -101.0, "zoom": 5.3},
    "Ohio": {"lat": 40.4, "lon": -82.9, "zoom": 5.5},
    "Oklahoma": {"lat": 35.0, "lon": -97.1, "zoom": 5.3},
    "Oregon": {"lat": 43.8, "lon": -120.6, "zoom": 5.1},
    "Pennsylvania": {"lat": 41.2, "lon": -77.2, "zoom": 5.5},
    "Rhode Island": {"lat": 41.6, "lon": -71.5, "zoom": 7.6},
    "South Carolina": {"lat": 33.8, "lon": -81.2, "zoom": 5.6},
    "South Dakota": {"lat": 44.0, "lon": -99.9, "zoom": 5.3},
    "Tennessee": {"lat": 35.5, "lon": -86.6, "zoom": 5.5},
    "Texas": {"lat": 31.9, "lon": -99.9, "zoom": 4.4},
    "Utah": {"lat": 39.3, "lon": -111.1, "zoom": 5.1},
    "Vermont": {"lat": 44.6, "lon": -72.6, "zoom": 6.3},
    "Virginia": {"lat": 37.4, "lon": -78.7, "zoom": 5.5},
    "Washington": {"lat": 47.8, "lon": -120.7, "zoom": 5.3},
    "West Virginia": {"lat": 38.6, "lon": -80.5, "zoom": 5.9},
    "Wisconsin": {"lat": 43.8, "lon": -88.8, "zoom": 5.3},
    "Wyoming": {"lat": 43.1, "lon": -107.3, "zoom": 5.1},
    "District of Columbia": {"lat": 38.9, "lon": -77.0, "zoom": 9.7},
}

# adatbetöltés, előfeldolg.

def load_data():
    df = pd.read_csv("map_data.csv")
    df["MRD"] = pd.to_numeric(df["MRD"], errors="coerce").fillna(0)
    df["CLR"] = pd.to_numeric(df["CLR"], errors="coerce").fillna(0)
    df["YEAR"] = pd.to_numeric(df["YEAR"], errors="coerce")
    df["Unsolved"] = (df["MRD"] - df["CLR"]).clip(lower=0)

    df["State_Clean"] = df["State"].astype(str).str.strip()
    df["State_Clean"] = df["State_Clean"].apply(lambda x: code_to_state.get(x, x))
    df["State_Code"] = df["State_Clean"].map(state_to_code).fillna(df["State_Clean"])
    df["Region"] = df["State_Clean"].map(state_to_region).fillna("Egyéb")
    df["Agency_Clean"] = df["Name"].fillna(df["Agency"]).astype(str).str.strip()
    return df


def load_states_geojson():
    url = "https://raw.githubusercontent.com/PublicaMundi/MappingAPI/master/data/geojson/us-states.json"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_counties_geojson():
    url = "https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_location_helper():
    candidate_paths = [
        "location_helper.csv",
        os.path.join("data", "location_helper.csv"),
        "us_county_coords.csv",
        os.path.join("data", "us_county_coords.csv"),
    ]

    for path in candidate_paths:
        if os.path.exists(path):
            try:
                loc_df = pd.read_csv(path, dtype={"cfips": str})
                loc_df.columns = [c.strip().lower() for c in loc_df.columns]

                lat_c = [c for c in loc_df.columns if "lat" in c][0]
                lon_c = [c for c in loc_df.columns if "lon" in c or "lng" in c][0]
                name_c = [c for c in loc_df.columns if "name" in c or "county" in c][0]

                loc_df["lat"] = pd.to_numeric(loc_df[lat_c], errors="coerce")
                loc_df["lon"] = pd.to_numeric(loc_df[lon_c], errors="coerce")

                if "cfips" in loc_df.columns:
                    loc_df["fips_clean"] = loc_df["cfips"].astype(str).str.split(".").str[0].str.zfill(5)
                    loc_df["state_fips"] = loc_df["fips_clean"].str[:2]
                    loc_df["state_norm"] = loc_df["state_fips"].map(fips_to_state_code)
                elif "state" in loc_df.columns:
                    loc_df["state_norm"] = loc_df["state"].astype(str).str.strip().str.upper()
                else:
                    loc_df["state_norm"] = ""

                loc_df["county_norm"] = (
                    loc_df[name_c]
                    .astype(str)
                    .str.lower()
                    .str.replace(r"\b(county|parish|borough|census area)\b", "", case=False, regex=True)
                    .str.strip()
                )

                clean_db = loc_df[["state_norm", "county_norm", "fips_clean", "lat", "lon"]].dropna().drop_duplicates(
                    subset=["state_norm", "county_norm"]
                )

                for (st_code, c_name), (o_lat, o_lon) in population_seat_overrides.items():
                    mask = (clean_db["state_norm"] == st_code) & (clean_db["county_norm"] == c_name)
                    if mask.any():
                        clean_db.loc[mask, "lat"] = o_lat
                        clean_db.loc[mask, "lon"] = o_lon
                    else:
                        clean_db = pd.concat(
                            [
                                clean_db,
                                pd.DataFrame(
                                    [{"state_norm": st_code, "county_norm": c_name, "fips_clean": "", "lat": o_lat, "lon": o_lon}]
                                ),
                            ],
                            ignore_index=True,
                        )

                if not clean_db.empty:
                    return clean_db
            except Exception:
                continue
    return pd.DataFrame()


df = load_data()
us_geojson = load_states_geojson()
counties_geojson = load_counties_geojson()
coords_db = load_location_helper()

is_v6 = hasattr(px, "choropleth_map")
choropleth_map_fn = getattr(px, "choropleth_map", None) or getattr(px, "choropleth_mapbox", None)
style_key = "map_style" if is_v6 else "mapbox_style"

min_year = int(df["YEAR"].dropna().min())
max_year = int(df["YEAR"].dropna().max())
default_start = max(min_year, 2015)
default_end = min(max_year, 2025)

region_list = ["USA (Összes Régió)"] + list(us_hierarchy.keys())
all_states_list = ["Összes Állam"] + sorted(list(state_to_code.keys()))

# dash app, bootstrap, cím

app = Dash(
    __name__,
    external_stylesheets=[dbc.themes.DARKLY, dbc.icons.BOOTSTRAP],
    title="Amerikai emberölési ügyek és felderítési ráták elemzése",
)
server = app.server

app.index_string = """
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
        <style>
            @keyframes fadeSlideUp {
                0% { opacity: 0; transform: translateY(10px); }
                100% { opacity: 1; transform: translateY(0); }
            }
            body {
                background-color: #0b0f17;
                color: #e6edf3;
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            }
            .dash-card {
                background: linear-gradient(145deg, #131924 0%, #0f141e 100%);
                border: 1px solid #263042;
                border-radius: 12px;
                padding: 1.25rem;
                box-shadow: 0 6px 20px rgba(0, 0, 0, 0.35);
                transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1),
                            border-color 0.25s ease,
                            box-shadow 0.25s ease;
                animation: fadeSlideUp 0.45s ease-out;
            }
            .dash-card:hover {
                border-color: #3b4b68;
                box-shadow: 0 10px 26px rgba(0, 0, 0, 0.5);
            }
            .kpi-card {
                background: linear-gradient(145deg, #151c29 0%, #101520 100%);
                border: 1px solid #263042;
                border-radius: 12px;
                padding: 1.1rem 1.2rem;
                transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
            }
            .kpi-card:hover {
                transform: translateY(-3px);
                border-color: #00E5FF;
                box-shadow: 0 8px 20px rgba(0, 229, 255, 0.12);
            }
            .kpi-value {
                transition: all 0.35s ease;
            }
            .icon-badge {
                display: inline-flex;
                align-items: center;
                justify-content: center;
                width: 34px;
                height: 34px;
                border-radius: 8px;
                margin-right: 10px;
                font-size: 1.05rem;
            }
            .Select-control, .Select-menu-outer {
                background-color: #161d2b !important;
                color: #e6edf3 !important;
                border-color: #2d394f !important;
            }
            .Select-value-label, .Select-placeholder {
                color: #e6edf3 !important;
            }
            /* Sötét módú slider tooltip buborékok */
            .rc-slider-tooltip-inner {
                background-color: #1a2232 !important;
                color: #00E5FF !important;
                border: 1px solid #303d54 !important;
                box-shadow: 0 3px 10px rgba(0, 0, 0, 0.55) !important;
                font-weight: 600;
                font-size: 12px;
                padding: 3px 7px;
            }
            .rc-slider-tooltip-arrow {
                border-top-color: #1a2232 !important;
                border-bottom-color: #1a2232 !important;
            }
            ::-webkit-scrollbar {
                width: 8px;
                height: 8px;
            }
            ::-webkit-scrollbar-track {
                background: #0b0f17;
            }
            ::-webkit-scrollbar-thumb {
                background: #263042;
                border-radius: 4px;
            }
            ::-webkit-scrollbar-thumb:hover {
                background: #3d4d6b;
            }
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
"""


def section_header(icon_cls, title_id=None, title_text=None, accent_bg="rgba(0, 229, 255, 0.12)", accent_color="#00E5FF"):
    title_el = (
        html.H4(id=title_id, className="fw-bold text-light mb-0")
        if title_id
        else html.H4(title_text, className="fw-bold text-light mb-0")
    )
    return html.Div(
        [
            html.Span(
                html.I(className=f"bi {icon_cls}"),
                className="icon-badge",
                style={"backgroundColor": accent_bg, "color": accent_color},
            ),
            title_el,
        ],
        className="d-flex align-items-center mb-2",
    )


sidebar = html.Div(
    [
        html.Div(
            [
                html.I(className="bi bi-shield-shaded text-danger me-2 fs-4"),
                html.Span("MAP & FBI UCR", className="fw-bold text-uppercase small text-secondary", style={"letterSpacing": "1px"}),
            ],
            className="d-flex align-items-center mb-3",
        ),
        html.Div(
            [
                html.I(className="bi bi-globe-americas text-info me-2"),
                html.Span("Földrajzi fókusz", className="fw-bold text-light"),
            ],
            className="d-flex align-items-center mb-2",
        ),
        html.Label("1. Régió:", className="small text-secondary fw-semibold mb-1"),
        dcc.Dropdown(
            id="region-dropdown",
            options=[{"label": r, "value": r} for r in region_list],
            value="USA (Összes Régió)",
            clearable=False,
            className="mb-3",
        ),
        html.Label("2. Állam:", className="small text-secondary fw-semibold mb-1"),
        dcc.Dropdown(
            id="state-dropdown",
            options=[{"label": s, "value": s} for s in all_states_list],
            value="Összes Állam",
            clearable=False,
            className="mb-2",
        ),
        dbc.Button(
            [html.I(className="bi bi-arrow-counterclockwise me-2"), "Vissza az országos nézethez"],
            id="reset-map-btn",
            color="danger",
            outline=True,
            size="sm",
            className="w-100 mb-3",
        ),
        html.Hr(style={"borderColor": BORDER_COLOR}),
        html.Div(
            [
                html.I(className="bi bi-sliders text-info me-2"),
                html.Span("Paraméterek & metrikák", className="fw-bold text-light"),
            ],
            className="d-flex align-items-center mb-3",
        ),
        html.Label("Megfigyelt Időszak:", className="small text-secondary fw-semibold mb-1"),
        dcc.RangeSlider(
            id="year-slider",
            min=min_year,
            max=max_year,
            step=1,
            value=[default_start, default_end],
            marks={y: {"label": str(y), "style": {"color": TEXT_MUTED, "fontSize": "11px"}} for y in range(min_year, max_year + 1, 10)},
            tooltip={"placement": "bottom", "always_visible": True},
            className="mb-4",
        ),
        html.Label("Fő elemzési metrika:", className="small text-secondary fw-semibold mb-1"),
        dcc.RadioItems(
            id="focus-metric-radio",
            options=[
                {"label": " Megoldatlan Esetek Száma", "value": "Megoldatlan Esetek Száma"},
                {"label": " Megoldási Arány (%)", "value": "Megoldási Arány (%)"},
            ],
            value="Megoldatlan Esetek Száma",
            labelStyle={"display": "block", "marginBottom": "8px", "fontSize": "0.92rem", "color": "#e6edf3"},
            className="mb-2",
        ),
        html.Small(
            "Átváltja az összes diagram fókuszát a megoldatlan esetszámok és a százalékos felderítési hatékonyság között.",
            style={"color": TEXT_MUTED},
            className="d-block mb-3",
        ),
        html.Label("Min. Esetszám / Kapitányság:", className="small text-secondary fw-semibold mb-1"),
        dcc.Slider(
            id="agency-threshold-slider",
            min=10,
            max=150,
            step=10,
            value=30,
            marks={v: {"label": str(v), "style": {"color": TEXT_MUTED, "fontSize": "11px"}} for v in [10, 50, 100, 150]},
            tooltip={"placement": "bottom", "always_visible": True},
            className="mb-3",
        ),
        html.Hr(style={"borderColor": BORDER_COLOR}),
        html.Div(
            [
                html.I(className="bi bi-play-circle text-danger me-2"),
                html.Span("Animáció vezérlés", className="fw-bold text-light"),
            ],
            className="d-flex align-items-center mb-2",
        ),
        dbc.Switch(
            id="animate-map-switch",
            label="Térkép animálása évenként",
            value=False,
            className="mb-2 text-light",
        ),
        html.Small(
            "Bekapcsoláskor az állami térkép évenkénti lejátszó sávot kap (Play / Pause).",
            style={"color": TEXT_MUTED},
            className="d-block",
        ),
    ],
    style={
        "position": "fixed",
        "top": 0,
        "left": 0,
        "bottom": 0,
        "width": "19.5rem",
        "padding": "1.5rem 1.25rem",
        "backgroundColor": SIDEBAR_BG,
        "borderRight": f"1px solid {BORDER_COLOR}",
        "overflowY": "auto",
        "zIndex": 1000,
    },
)

content = html.Div(
    [
        # header
        html.Div(
            [
                html.H2("Amerikai emberölési ügyek és felderítési ráták elemzése", className="fw-bold text-light mb-1"),
                html.Div(
                    [
                        html.I(className="bi bi-geo-alt-fill text-danger me-2"),
                        html.Span(id="breadcrumb-subtitle"),
                    ],
                    style={"color": TEXT_MUTED},
                    className="d-flex align-items-center mb-3",
                ),
            ]
        ),

        # kpi, gauge
        dbc.Row(
            [
                dbc.Col(
                    [
                        dbc.Row(
                            [
                                dbc.Col(
                                    html.Div(
                                        [
                                            html.Div(
                                                [
                                                    html.I(className="bi bi-file-earmark-bar-graph text-info me-2"),
                                                    html.Span("Regisztrált gyilkosságok", style={"color": TEXT_MUTED, "fontSize": "0.85rem"}),
                                                ],
                                                className="d-flex align-items-center",
                                            ),
                                            html.H3(id="kpi-murders", className="fw-bold text-light mb-0 mt-2 kpi-value"),
                                        ],
                                        className="kpi-card",
                                    ),
                                    md=4,
                                ),
                                dbc.Col(
                                    html.Div(
                                        [
                                            html.Div(
                                                [
                                                    html.I(className="bi bi-check2-circle text-success me-2"),
                                                    html.Span("Megoldott esetek", style={"color": TEXT_MUTED, "fontSize": "0.85rem"}),
                                                ],
                                                className="d-flex align-items-center",
                                            ),
                                            html.H3(id="kpi-cleared", className="fw-bold mb-0 mt-2 kpi-value", style={"color": "#4caf50"}),
                                        ],
                                        className="kpi-card",
                                    ),
                                    md=4,
                                ),
                                dbc.Col(
                                    html.Div(
                                        [
                                            html.Div(
                                                [
                                                    html.I(className="bi bi-clock-history text-danger me-2"),
                                                    html.Span("Megoldatlan ügyek", style={"color": TEXT_MUTED, "fontSize": "0.85rem"}),
                                                ],
                                                className="d-flex align-items-center",
                                            ),
                                            html.H3(id="kpi-unsolved", className="fw-bold mb-0 mt-2 kpi-value", style={"color": "#ff5252"}),
                                        ],
                                        className="kpi-card",
                                    ),
                                    md=4,
                                ),
                            ],
                            className="g-3 mb-2",
                        ),
                        html.Small(
                            [
                                html.I(className="bi bi-database-check me-1 text-secondary"),
                                "A Murder Accountability Project és az FBI UCR adatbázisára épülő hivatalos adatok.",
                            ],
                            style={"color": TEXT_MUTED},
                        ),
                    ],
                    lg=8,
                    className="d-flex flex-column justify-content-center",
                ),
                dbc.Col(
                    html.Div(
                        dcc.Graph(id="gauge-chart", config={"displayModeBar": False}, style={"height": "180px"}),
                        className="dash-card",
                        style={"padding": "0.4rem"},
                    ),
                    lg=4,
                ),
            ],
            className="align-items-center mb-3",
        ),

        #összefoglalás fent
        html.Div(
            [
                html.I(className="bi bi-info-circle-fill text-info me-2 fs-5"),
                html.Div(id="quick-summary-banner"),
            ],
            style={
                "backgroundColor": "rgba(0, 229, 255, 0.08)",
                "border": "1px solid rgba(0, 229, 255, 0.30)",
                "borderRadius": "10px",
                "padding": "0.9rem 1.15rem",
                "color": "#e6edf3",
            },
            className="d-flex align-items-center mb-4",
        ),

        # térkép
        html.Div(
            [
                section_header("bi-map-fill", title_id="map-section-title", accent_bg="rgba(224, 79, 69, 0.15)", accent_color="#E04F45"),
                html.Small(
                    "Kattintson közvetlenül bármelyik államra a térképen a megyei szintű nézethez, vagy használja az oldalsávot.",
                    style={"color": TEXT_MUTED},
                    className="d-block mb-3",
                ),
                dcc.Loading(
                    dcc.Graph(id="main-choropleth-map", style={"height": "550px"}),
                    type="circle",
                    color="#E04F45",
                ),
                html.Small(id="map-caption", style={"color": TEXT_MUTED}, className="d-block mt-2"),
            ],
            className="dash-card mb-4",
        ),

        # idősor
        html.Div(
            [
                section_header("bi-graph-up-arrow", title_id="timeseries-section-title"),
                dcc.Graph(id="dual-timeseries-chart", style={"height": "460px"}),
                html.Small(id="timeseries-caption", style={"color": TEXT_MUTED}, className="d-block mt-2"),
            ],
            className="dash-card mb-4",
        ),

        # anomáliák
        html.Div(
            [
                section_header("bi-exclamation-triangle-fill", title_id="anomaly-section-title", accent_bg="rgba(255, 179, 0, 0.15)", accent_color="#FFB300"),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                dcc.Graph(id="anomaly-scatter-chart", style={"height": "420px"}),
                                html.Small(id="anomaly-scatter-caption", style={"color": TEXT_MUTED}, className="d-block mt-2"),
                            ],
                            lg=6,
                        ),
                        dbc.Col(
                            [
                                html.Div(id="anomaly-table-container", style={"height": "420px", "overflowY": "auto"}),
                                html.Small(
                                    "A táblázat a bal oldali anomália-diagramon szereplő kiugró esetek pontos számszerű értékeit és szórásbeli eltérését (Z-Score) részletezi.",
                                    style={"color": TEXT_MUTED},
                                    className="d-block mt-2",
                                ),
                            ],
                            lg=6,
                        ),
                    ]
                ),
            ],
            className="dash-card mb-4",
        ),

        # 4. Kvadráns mátrix
        html.Div(
            [
                section_header("bi-grid-1x2-fill", title_text="Kapitányságok fejlődési és visszaesési dinamikája"),
                dcc.Graph(id="quadrant-matrix-chart", style={"height": "600px"}),
                html.Small(id="quadrant-caption", style={"color": TEXT_MUTED}, className="d-block mt-2"),
            ],
            className="dash-card mb-4",
        ),

        # ügyth., backlog, top10
        html.Div(
            [
                section_header("bi-bar-chart-line-fill", title_id="workload-section-title", accent_bg="rgba(224, 79, 69, 0.15)", accent_color="#E04F45"),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                dcc.Graph(id="workload-scatter-chart", style={"height": "450px"}),
                                html.Small(id="workload-scatter-caption", style={"color": TEXT_MUTED}, className="d-block mt-2"),
                            ],
                            lg=6,
                        ),
                        dbc.Col(
                            [
                                dcc.Graph(id="top10-bar-chart", style={"height": "450px"}),
                                html.Small(id="top10-bar-caption", style={"color": TEXT_MUTED}, className="d-block mt-2"),
                            ],
                            lg=6,
                        ),
                    ]
                ),
            ],
            className="dash-card mb-4",
        ),

        # mozgásdiagram
        html.Div(
            [
                section_header("bi-play-btn-fill", title_text="Éves dinamika: Esetszám és felderítési arány mozgása (Animáció)", accent_bg="rgba(76, 175, 80, 0.15)", accent_color="#4caf50"),
                html.Small(
                    "Nyomja meg a Play gombot a kapitányságok éves elmozdulásának megtekintéséhez (buborékméret = megoldatlan esetek).",
                    style={"color": TEXT_MUTED},
                    className="d-block mb-2",
                ),
                dcc.Graph(id="animated-motion-scatter", style={"height": "500px"}),
            ],
            className="dash-card mb-4",
        ),

        # adattábla
        html.Div(
            [
                section_header("bi-table", title_id="detail-table-title"),
                dash_table.DataTable(
                    id="detail-data-table",
                    page_size=15,
                    sort_action="native",
                    filter_action="native",
                    style_table={"overflowX": "auto", "height": "420px", "overflowY": "auto"},
                    style_cell={
                        "textAlign": "left",
                        "padding": "9px 12px",
                        "fontFamily": "sans-serif",
                        "fontSize": "13px",
                        "backgroundColor": CARD_BG,
                        "color": "#e6edf3",
                        "border": f"1px solid {BORDER_COLOR}",
                    },
                    style_header={
                        "backgroundColor": "#1c2433",
                        "color": "#ffffff",
                        "fontWeight": "bold",
                        "borderBottom": f"2px solid {BORDER_COLOR}",
                    },
                    style_filter={
                        "backgroundColor": DARK_BG,
                        "color": "#e6edf3",
                    },
                    style_data_conditional=[
                        {"if": {"row_index": "odd"}, "backgroundColor": "#171f2c"}
                    ],
                ),
                html.Small(id="detail-table-caption", style={"color": TEXT_MUTED}, className="d-block mt-2"),
            ],
            className="dash-card mb-5",
        ),
    ],
    style={
        "marginLeft": "20.2rem",
        "marginRight": "1.2rem",
        "padding": "1.5rem 0.75rem",
    },
)

app.layout = html.Div([sidebar, content], style={"backgroundColor": DARK_BG, "minHeight": "100vh"})


# segédfgv-ek

def get_filtered_df(region, state, year_range):
    filtered = df[(df["YEAR"] >= year_range[0]) & (df["YEAR"] <= year_range[1])].copy()
    if region != "USA (Összes Régió)":
        filtered = filtered[filtered["Region"] == region]
    if state != "Összes Állam":
        filtered = filtered[filtered["State_Clean"] == state]
    return filtered


def apply_dark_layout(fig, height=440, margin=None, show_legend=True):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height,
        margin=margin or dict(l=10, r=25, t=45, b=15),
        showlegend=show_legend,
        uirevision="constant",
        transition={"duration": 600, "easing": "cubic-in-out"},
        font=dict(color="#e6edf3"),
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,0.07)", zerolinecolor="rgba(255,255,255,0.15)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.07)", zerolinecolor="rgba(255,255,255,0.15)")
    return fig


# callback: dropdown, térkép, reset gomb

@callback(
    Output("state-dropdown", "options"),
    Output("state-dropdown", "value"),
    Input("region-dropdown", "value"),
    Input("main-choropleth-map", "clickData"),
    Input("reset-map-btn", "n_clicks"),
    State("state-dropdown", "value"),
)
def sync_geo_dropdowns(selected_region, map_click, reset_clicks, current_state):
    triggered_id = ctx.triggered_id

    if selected_region == "USA (Összes Régió)":
        valid_states = sorted(list(state_to_code.keys()))
    else:
        valid_states = sorted(list(us_hierarchy[selected_region].keys()))

    options = [{"label": s, "value": s} for s in (["Összes Állam"] + valid_states)]

    if triggered_id == "reset-map-btn":
        return options, "Összes Állam"

    if triggered_id == "main-choropleth-map" and map_click and current_state == "Összes Állam":
        clicked_loc = map_click["points"][0].get("location")
        if clicked_loc in valid_states:
            return options, clicked_loc

    if current_state not in valid_states:
        return options, "Összes Állam"

    return options, current_state


# 6.callback: kpi-ok, gauge, térkép

@callback(
    Output("breadcrumb-subtitle", "children"),
    Output("kpi-murders", "children"),
    Output("kpi-cleared", "children"),
    Output("kpi-unsolved", "children"),
    Output("gauge-chart", "figure"),
    Output("map-section-title", "children"),
    Output("main-choropleth-map", "figure"),
    Output("map-caption", "children"),
    Input("region-dropdown", "value"),
    Input("state-dropdown", "value"),
    Input("year-slider", "value"),
    Input("focus-metric-radio", "value"),
    Input("animate-map-switch", "value"),
)
def update_header_and_map(selected_region, selected_state, year_range, focus_metric, animate_map):
    is_unsolved_mode = focus_metric == "Megoldatlan Esetek Száma"
    filtered = get_filtered_df(selected_region, selected_state, year_range)

    b_region = selected_region if selected_region != "USA (Összes Régió)" else "Országos"
    b_state = selected_state if selected_state != "Összes Állam" else "Minden Állam"
    subtitle = f"Földrajzi szint: USA → {b_region} → {b_state}  |  Időszak: {year_range[0]} – {year_range[1]}  |  Aktív nézet: {focus_metric}"

    total_murders = filtered["MRD"].sum()
    total_cleared = filtered["CLR"].sum()
    total_unsolved = filtered["Unsolved"].sum()
    clearance_rate = (total_cleared / total_murders * 100) if total_murders > 0 else 0.0

    # Gauge Diagram
    fig_gauge = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=clearance_rate,
            number={"suffix": "%", "font": {"size": 26, "color": "#ffffff"}},
            title={"text": "Felderítési hatékonyság", "font": {"size": 13, "color": TEXT_MUTED}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": TEXT_MUTED},
                "bar": {"color": "#E04F45" if clearance_rate < 55 else COLOR_LINE_RATE},
                "bgcolor": DARK_BG,
                "steps": [
                    {"range": [0, 50], "color": "rgba(184, 29, 36, 0.30)"},
                    {"range": [50, 65], "color": "rgba(230, 126, 34, 0.25)"},
                    {"range": [65, 100], "color": "rgba(0, 180, 216, 0.25)"},
                ],
                "threshold": {"line": {"color": COLOR_LINE_BENCH, "width": 3}, "thickness": 0.85, "value": 60},
            },
        )
    )
    fig_gauge.update_layout(
        template="plotly_dark",
        height=175,
        margin=dict(l=15, r=15, t=42, b=5),
        paper_bgcolor="rgba(0,0,0,0)",
        uirevision="constant",
        transition={"duration": 600, "easing": "cubic-in-out"},
    )

    color_col = "Unsolved_Cases" if is_unsolved_mode else "Clearance_Rate"
    color_scale = unsolved_color_scale if is_unsolved_mode else clearance_color_scale
    legend_label = "Megoldatlan" if is_unsolved_mode else "Ráta (%)"

    if selected_state == "Összes Állam":
        if selected_region != "USA (Összes Régió)":
            cam = map_cameras.get(selected_region, map_cameras["USA (Összes Régió)"])
            map_title = f"{selected_region} régió - Állami hőtérkép ({focus_metric})"
        else:
            cam = map_cameras["USA (Összes Régió)"]
            map_title = f"USA országos felderítési hőtérkép ({focus_metric})"

        if animate_map:
            state_agg = (
                filtered.groupby(["YEAR", "State_Clean"])
                .agg(
                    Total_Murders=("MRD", "sum"),
                    Total_Cleared=("CLR", "sum"),
                    Unsolved_Cases=("Unsolved", "sum"),
                )
                .reset_index()
                .sort_values("YEAR")
            )
        else:
            state_agg = (
                filtered.groupby("State_Clean")
                .agg(
                    Total_Murders=("MRD", "sum"),
                    Total_Cleared=("CLR", "sum"),
                    Unsolved_Cases=("Unsolved", "sum"),
                )
                .reset_index()
            )

        state_agg["Clearance_Rate"] = (
            (state_agg["Total_Cleared"] / state_agg["Total_Murders"] * 100)
            .replace([np.inf, -np.inf], np.nan)
            .fillna(0)
            .round(1)
        )

        max_val = float(state_agg[color_col].quantile(0.95)) if not state_agg.empty and is_unsolved_mode else 100.0
        range_c = [0, max(10.0, max_val)] if is_unsolved_mode else [0, 100]

        map_kwargs = {
            "geojson": us_geojson,
            "locations": "State_Clean",
            "featureidkey": "properties.name",
            "color": color_col,
            "color_continuous_scale": color_scale,
            "range_color": range_c,
            "zoom": cam["zoom"],
            "center": {"lat": cam["lat"], "lon": cam["lon"]},
            style_key: "carto-darkmatter",
            "opacity": 0.85,
            "labels": {color_col: legend_label},
        }
        if animate_map and not state_agg.empty:
            map_kwargs["animation_frame"] = "YEAR"

        fig_map = choropleth_map_fn(state_agg, **map_kwargs)
        fig_map.update_traces(
            marker_line_width=1.2,
            marker_line_color=DARK_BG,
            hovertemplate=(
                "<b>Állam: %{location}</b><br>"
                "Regisztrált gyilkosságok: %{customdata[0]:,}<br>"
                "Megoldott esetek: %{customdata[1]:,}<br>"
                "Megoldatlan ügyek: %{customdata[2]:,}<br>"
                "Felderítési arány: %{customdata[3]:.1f}%<extra></extra>"
            ),
            customdata=state_agg[["Total_Murders", "Total_Cleared", "Unsolved_Cases", "Clearance_Rate"]],
        )
        fig_map.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=10, b=0),
            height=550,
            clickmode="event+select",
            transition={"duration": 600, "easing": "cubic-in-out"},
        )
        map_caption = (
            f"A térkép az egyes államok összesített adatait jeleníti meg ({focus_metric} szerinti színezéssel) sötét térképi alapon."
        )
    else:
        cam = map_cameras.get(selected_state, map_cameras["USA (Összes Régió)"])
        map_title = f"{selected_state} - Helyi megyei klasztertérkép ({focus_metric})"

        geo_agg = (
            filtered.groupby(["County", "State_Clean", "State_Code"])
            .agg(
                Total_Murders=("MRD", "sum"),
                Total_Cleared=("CLR", "sum"),
                Unsolved_Cases=("Unsolved", "sum"),
            )
            .reset_index()
        )
        geo_agg["Clearance_Rate"] = (
            (geo_agg["Total_Cleared"] / geo_agg["Total_Murders"] * 100)
            .replace([np.inf, -np.inf], np.nan)
            .fillna(0)
            .round(1)
        )

        geo_agg["county_clean"] = (
            geo_agg["County"]
            .astype(str)
            .str.split(",")
            .str[0]
            .str.replace(r"\b(county|parish|borough|census area)\b", "", case=False, regex=True)
            .str.strip()
            .str.lower()
        )

        if not coords_db.empty:
            merged_geo = pd.merge(
                geo_agg,
                coords_db[["state_norm", "county_norm", "fips_clean"]],
                left_on=["State_Code", "county_clean"],
                right_on=["state_norm", "county_norm"],
                how="inner",
            )
        else:
            merged_geo = pd.DataFrame()

        if not merged_geo.empty:
            choropleth_county_kwargs = {
                "geojson": counties_geojson,
                "locations": "fips_clean",
                "featureidkey": "id",
                "color": color_col,
                "color_continuous_scale": color_scale,
                "zoom": cam["zoom"],
                "center": {"lat": cam["lat"], "lon": cam["lon"]},
                "labels": {
                    "Unsolved_Cases": "Megoldatlan",
                    "Clearance_Rate": "Ráta (%)",
                    "Total_Murders": "Összes eset",
                },
                style_key: "carto-darkmatter",
                "opacity": 0.88,
            }

            fig_map = choropleth_map_fn(merged_geo, **choropleth_county_kwargs)
            fig_map.update_traces(
                marker_line_width=0.8,
                marker_line_color=BORDER_COLOR,
                hovertemplate=(
                    "<b>Megye: %{customdata[0]}</b><br>"
                    "Regisztrált gyilkosságok: %{customdata[1]:,}<br>"
                    "Megoldott esetek: %{customdata[2]:,}<br>"
                    "Megoldatlan ügyek: %{customdata[3]:,}<br>"
                    "Felderítési arány: %{customdata[4]:.1f}%<extra></extra>"
                ),
                customdata=merged_geo[["County", "Total_Murders", "Total_Cleared", "Unsolved_Cases", "Clearance_Rate"]],
            )

            state_feature = [f for f in us_geojson["features"] if f["properties"]["name"] == selected_state]
            if state_feature:
                single_state_geojson = {"type": "FeatureCollection", "features": state_feature}
                outline_cls = getattr(go, "Choroplethmap", None) or getattr(go, "Choroplethmapbox", None)
                if outline_cls:
                    fig_map.add_trace(
                        outline_cls(
                            geojson=single_state_geojson,
                            locations=[selected_state],
                            featureidkey="properties.name",
                            z=[1],
                            colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
                            showscale=False,
                            marker_line_width=2.8,
                            marker_line_color="#00E5FF",
                            hoverinfo="skip",
                        )
                    )

            fig_map.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=0, r=0, t=10, b=0),
                height=550,
                transition={"duration": 600, "easing": "cubic-in-out"},
            )
        else:
            fig_map = go.Figure()
            fig_map.add_annotation(
                text=f"Nem sikerült betölteni {selected_state} megyéinek adatait a 'location_helper.csv' fájlból.",
                showarrow=False,
            )
            apply_dark_layout(fig_map, height=550, show_legend=False)

        map_caption = (
            f"{selected_state} megyei szintű térképe a hivatalos FIPS azonosítók alapján ({focus_metric} szerinti színezéssel). "
            "A világoskék külső kontúrvonal az államhatárt jelzi."
        )

    return (
        subtitle,
        f"{int(total_murders):,}",
        f"{int(total_cleared):,}",
        f"{int(total_unsolved):,}",
        fig_gauge,
        map_title,
        fig_map,
        map_caption,
    )



@callback(
    Output("quick-summary-banner", "children"),
    Output("timeseries-section-title", "children"),
    Output("dual-timeseries-chart", "figure"),
    Output("timeseries-caption", "children"),
    Output("anomaly-section-title", "children"),
    Output("anomaly-scatter-chart", "figure"),
    Output("anomaly-scatter-caption", "children"),
    Output("anomaly-table-container", "children"),
    Output("quadrant-matrix-chart", "figure"),
    Output("quadrant-caption", "children"),
    Output("workload-section-title", "children"),
    Output("workload-scatter-chart", "figure"),
    Output("workload-scatter-caption", "children"),
    Output("top10-bar-chart", "figure"),
    Output("top10-bar-caption", "children"),
    Output("animated-motion-scatter", "figure"),
    Output("detail-table-title", "children"),
    Output("detail-data-table", "data"),
    Output("detail-data-table", "columns"),
    Output("detail-table-caption", "children"),
    Input("region-dropdown", "value"),
    Input("state-dropdown", "value"),
    Input("year-slider", "value"),
    Input("focus-metric-radio", "value"),
    Input("agency-threshold-slider", "value"),
)
def update_analytical_charts(selected_region, selected_state, year_range, focus_metric, agency_threshold):
    is_unsolved_mode = focus_metric == "Megoldatlan Esetek Száma"
    filtered = get_filtered_df(selected_region, selected_state, year_range)

    total_murders = filtered["MRD"].sum()
    total_cleared = filtered["CLR"].sum()
    total_unsolved = filtered["Unsolved"].sum()
    clearance_rate = (total_cleared / total_murders * 100) if total_murders > 0 else 0.0

    # gyors áttekintő
    if not filtered.empty and total_murders > 0:
        ag_quick = (
            filtered.groupby(["Agency_Clean", "State_Clean"])
            .agg(MRD=("MRD", "sum"), CLR=("CLR", "sum"), Unsolved=("Unsolved", "sum"))
            .reset_index()
        )
        ag_quick["Rate"] = (ag_quick["CLR"] / ag_quick["MRD"] * 100).clip(0, 100)

        diff_bench = clearance_rate - 60.0
        bench_text = (
            f"{abs(diff_bench):.1f} százalékponttal a 60%-os benchmark felett"
            if diff_bench >= 0
            else f"{abs(diff_bench):.1f} százalékponttal a 60%-os benchmark alatt"
        )

        if is_unsolved_mode:
            top_row = ag_quick.sort_values(by="Unsolved", ascending=False).iloc[0]
            banner_content = html.Span(
                [
                    html.Strong(f"Gyors áttekintés — Megoldatlan esetszám fókusz ({year_range[0]}–{year_range[1]}): ", style={"color": "#00E5FF"}),
                    f"A területen összesen {int(total_unsolved):,} ügy maradt lezáratlan. A legnagyobb abszolút hátralékot a(z) ",
                    html.Strong(f"{top_row['Agency_Clean']} ({top_row['State_Clean']})"),
                    f" halmozta fel ({int(top_row['Unsolved']):,} megoldatlan eset).",
                ]
            )
        else:
            sig_quick = ag_quick[ag_quick["MRD"] >= agency_threshold]
            target_pool = sig_quick if not sig_quick.empty else ag_quick
            lowest_row = target_pool.sort_values(by=["Rate", "MRD"], ascending=[True, False]).iloc[0]
            banner_content = html.Span(
                [
                    html.Strong(f"Gyors áttekintés — Megoldási arány fókusz ({year_range[0]}–{year_range[1]}): ", style={"color": "#00E5FF"}),
                    f"A terület összesített felderítési rátája {clearance_rate:.1f}% ({bench_text}). A legalacsonyabb megoldási arányt (min. {agency_threshold} esetnél) a(z) ",
                    html.Strong(f"{lowest_row['Agency_Clean']} ({lowest_row['State_Clean']})"),
                    f" mutatta ({lowest_row['Rate']:.1f}%, {int(lowest_row['MRD']):,} esetből).",
                ]
            )
    else:
        banner_content = "Nincs megjeleníthető adat a megadott szűrési feltételekkel."

    # idősoros diagram
    ts_title = (
        "Éves ügymenet és megoldatlan esetszámok alakulása"
        if is_unsolved_mode
        else "Éves felderítési ráta és ügyforgalom alakulása"
    )
    yearly_agg = (
        filtered.groupby("YEAR")
        .agg(
            Murders=("MRD", "sum"),
            Cleared=("CLR", "sum"),
            Unsolved=("Unsolved", "sum"),
            Active_Agencies=("Agency_Clean", "nunique"),
        )
        .reset_index()
    )
    yearly_agg["Clearance_Rate"] = (
        (yearly_agg["Cleared"] / yearly_agg["Murders"] * 100)
        .replace([np.inf, -np.inf], np.nan)
        .fillna(0)
        .round(1)
    )

    fig_dual = make_subplots(specs=[[{"secondary_y": True}]])
    fig_dual.add_trace(
        go.Bar(
            x=yearly_agg["YEAR"],
            y=yearly_agg["Cleared"],
            name="Megoldott ügyek",
            marker_color=COLOR_CLEARED,
            opacity=0.88 if is_unsolved_mode else 0.30,
            hovertemplate="<b>Év: %{x}</b><br>Megoldott ügyek: %{y:,}<br>Adatszolgáltató szervek: %{customdata[0]:,}<extra></extra>",
            customdata=yearly_agg[["Active_Agencies"]],
        ),
        secondary_y=False,
    )
    fig_dual.add_trace(
        go.Bar(
            x=yearly_agg["YEAR"],
            y=yearly_agg["Unsolved"],
            name="Megoldatlan ügyek",
            marker_color=COLOR_UNSOLVED,
            opacity=0.96 if is_unsolved_mode else 0.35,
            hovertemplate="<b>Év: %{x}</b><br>Megoldatlan ügyek: %{y:,}<br>Adatszolgáltató szervek: %{customdata[0]:,}<extra></extra>",
            customdata=yearly_agg[["Active_Agencies"]],
        ),
        secondary_y=False,
    )
    fig_dual.add_trace(
        go.Scatter(
            x=yearly_agg["YEAR"],
            y=yearly_agg["Clearance_Rate"],
            name="Felderítési arány (%)",
            mode="lines+markers",
            line=dict(color=COLOR_LINE_RATE, width=2.4 if is_unsolved_mode else 4.2),
            opacity=0.70 if is_unsolved_mode else 1.0,
            marker=dict(size=6 if is_unsolved_mode else 9, color=COLOR_LINE_RATE, line=dict(color=DARK_BG, width=1.4)),
            hovertemplate="<b>Év: %{x}</b><br>Felderítési arány: %{y:.1f}%<br>Adatszolgáltató szervek: %{customdata[0]:,}<extra></extra>",
            customdata=yearly_agg[["Active_Agencies"]],
        ),
        secondary_y=True,
    )
    fig_dual.add_trace(
        go.Scatter(
            x=yearly_agg["YEAR"],
            y=[60] * len(yearly_agg),
            name="60% Benchmark",
            mode="lines",
            line=dict(color=COLOR_LINE_BENCH, width=2.0 if is_unsolved_mode else 2.8, dash="dash"),
            hoverinfo="skip",
        ),
        secondary_y=True,
    )
    apply_dark_layout(fig_dual, height=460, margin=dict(l=10, r=15, t=25, b=65))
    fig_dual.update_layout(
        barmode="stack",
        legend=dict(orientation="h", yanchor="top", y=-0.16, xanchor="center", x=0.5),
    )
    fig_dual.update_xaxes(title_text="Év", dtick=max(1, len(yearly_agg) // 12))
    fig_dual.update_yaxes(title_text="Éves esetszám", secondary_y=False)
    fig_dual.update_yaxes(title_text="Megoldási arány (%)", range=[0, 105], dtick=20, secondary_y=True, showgrid=False)

    ts_caption = (
        "Megoldatlan esetszám fókusz: az egymásra halmozott oszlopok (felső kármin: megoldatlan, alsó zöld: megoldott) emelik ki az éves ügytömeget a felderítési arány görbéje mellett."
        if is_unsolved_mode
        else "Megoldási arány fókusz: a kiemelt ciánkék trendvonal a felderítési hatékonyság éves változását követi a 60%-os benchmarkhoz képest, halványított háttéroszlopokkal."
    )

    # anomáliák
    anom_title = (
        "Anomáliás kiugrások a megoldatlan esetszámokban"
        if is_unsolved_mode
        else "Anomáliás visszaesések a megoldási arányban"
    )
    cluster_calc = (
        filtered.groupby(["Agency_Clean", "State_Clean", "YEAR"])
        .agg(Year_Murders=("MRD", "sum"), Year_Cleared=("CLR", "sum"), Year_Unsolved=("Unsolved", "sum"))
        .reset_index()
    )
    cluster_calc["Year_Rate"] = (
        (cluster_calc["Year_Cleared"] / cluster_calc["Year_Murders"] * 100)
        .replace([np.inf, -np.inf], np.nan)
        .fillna(0)
        .clip(0, 100)
    )

    agency_year_stats = (
        cluster_calc.groupby(["Agency_Clean", "State_Clean"])
        .agg(
            Mean_Unsolved=("Year_Unsolved", "mean"),
            Std_Unsolved=("Year_Unsolved", "std"),
            Mean_Rate=("Year_Rate", "mean"),
            Std_Rate=("Year_Rate", "std"),
            Mean_Murders=("Year_Murders", "mean"),
            Years_Reported=("YEAR", "count"),
        )
        .reset_index()
    )
    agency_year_stats = agency_year_stats[agency_year_stats["Years_Reported"] >= 3].copy()
    agency_year_stats["Std_Unsolved"] = agency_year_stats["Std_Unsolved"].fillna(0)
    agency_year_stats["Std_Rate"] = agency_year_stats["Std_Rate"].fillna(0)

    spikes = pd.merge(
        cluster_calc,
        agency_year_stats[["Agency_Clean", "State_Clean", "Mean_Unsolved", "Std_Unsolved", "Mean_Rate", "Std_Rate", "Mean_Murders"]],
        on=["Agency_Clean", "State_Clean"],
    )

    if is_unsolved_mode:
        spikes["Z_Score"] = np.where(
            spikes["Std_Unsolved"] > 0, (spikes["Year_Unsolved"] - spikes["Mean_Unsolved"]) / spikes["Std_Unsolved"], 0.0
        )
        spikes["Abs_Z"] = spikes["Z_Score"]
        notable_spikes = (
            spikes[(spikes["Z_Score"] >= 2.0) & (spikes["Year_Unsolved"] >= 5)]
            .sort_values(by="Z_Score", ascending=False)
            .head(15)
            .copy()
        )
    else:
        spikes["Z_Score"] = np.where(
            spikes["Std_Rate"] > 0, (spikes["Year_Rate"] - spikes["Mean_Rate"]) / spikes["Std_Rate"], 0.0
        )
        spikes["Abs_Z"] = spikes["Z_Score"].abs()
        notable_spikes = (
            spikes[(spikes["Z_Score"] <= -2.0) & (spikes["Year_Murders"] >= 5)]
            .sort_values(by="Z_Score", ascending=True)
            .head(15)
            .copy()
        )

    if not notable_spikes.empty:
        if is_unsolved_mode:
            fig_spike = px.scatter(
                notable_spikes,
                x="YEAR",
                y="Year_Unsolved",
                size="Abs_Z",
                color="Z_Score",
                hover_name="Agency_Clean",
                color_continuous_scale=unsolved_color_scale,
                title="Kiugró megoldatlan esetszámok (Z-Score ≥ +2.0)",
                labels={"YEAR": "Év", "Year_Unsolved": "Megoldatlan ügyek az évben", "Z_Score": "Z-Score"},
            )
            fig_spike.update_traces(
                marker=dict(line=dict(color="#ffffff", width=0.8)),
                hovertemplate=(
                    "<b>Kapitányság: %{hovertext}</b><br>Állam: %{customdata[0]}<br>Év: %{x}<br>"
                    "Megoldatlan ügyek: %{y:,}<br>Történelmi átlag: %{customdata[1]:.1f}<br>"
                    "Z-Score eltérés: +%{customdata[2]:.2f}<extra></extra>"
                ),
                customdata=notable_spikes[["State_Clean", "Mean_Unsolved", "Z_Score"]],
            )
            spike_display = notable_spikes[["Agency_Clean", "State_Clean", "YEAR", "Year_Unsolved", "Mean_Unsolved", "Z_Score"]].copy()
            spike_display["Z_Score"] = spike_display["Z_Score"].round(2)
            spike_display["Mean_Unsolved"] = spike_display["Mean_Unsolved"].round(1)
            spike_display = spike_display.rename(
                columns={
                    "Agency_Clean": "Kapitányság",
                    "State_Clean": "Állam",
                    "YEAR": "Év",
                    "Year_Unsolved": "Megoldatlan",
                    "Mean_Unsolved": "Történelmi átlag",
                    "Z_Score": "Z-Score eltérés",
                }
            )
        else:
            fig_spike = px.scatter(
                notable_spikes,
                x="YEAR",
                y="Year_Rate",
                size="Abs_Z",
                color="Z_Score",
                hover_name="Agency_Clean",
                color_continuous_scale=unsolved_color_scale[::-1],
                title="Hirtelen visszaesések a megoldási arányban (Z-Score ≤ -2.0)",
                labels={"YEAR": "Év", "Year_Rate": "Megoldási arány az évben (%)", "Z_Score": "Z-Score"},
            )
            fig_spike.update_traces(
                marker=dict(line=dict(color="#ffffff", width=0.8)),
                hovertemplate=(
                    "<b>Kapitányság: %{hovertext}</b><br>Állam: %{customdata[0]}<br>Év: %{x}<br>"
                    "Éves megoldási arány: %{y:.1f}%<br>Történelmi átlagos ráta: %{customdata[1]:.1f}%<br>"
                    "Z-Score eltérés: %{customdata[2]:.2f}<extra></extra>"
                ),
                customdata=notable_spikes[["State_Clean", "Mean_Rate", "Z_Score"]],
            )
            spike_display = notable_spikes[["Agency_Clean", "State_Clean", "YEAR", "Year_Rate", "Mean_Rate", "Z_Score"]].copy()
            spike_display["Year_Rate"] = spike_display["Year_Rate"].round(1)
            spike_display["Mean_Rate"] = spike_display["Mean_Rate"].round(1)
            spike_display["Z_Score"] = spike_display["Z_Score"].round(2)
            spike_display = spike_display.rename(
                columns={
                    "Agency_Clean": "Kapitányság",
                    "State_Clean": "Állam",
                    "YEAR": "Év",
                    "Year_Rate": "Éves ráta (%)",
                    "Mean_Rate": "Átlagos ráta (%)",
                    "Z_Score": "Z-Score eltérés",
                }
            )

        apply_dark_layout(fig_spike, height=420, margin=dict(l=10, r=25, t=45, b=10))
        anom_table = dbc.Table.from_dataframe(
            spike_display, striped=True, bordered=True, hover=True, size="sm", className="table-dark mb-0"
        )
    else:
        fig_spike = go.Figure()
        fig_spike.add_annotation(text="Nem található statisztikailag kirívó anomália.", showarrow=False)
        apply_dark_layout(fig_spike, height=420, show_legend=False)
        anom_table = html.P("Nincs megjeleníthető adat.", style={"color": TEXT_MUTED})

    anom_scatter_caption = (
        "A buborékdiagram azokat az éveket és kapitányságokat emeli ki, ahol a lezáratlan ügyek száma legalább 2.0 szórással (Z-Score ≥ +2.0) meghaladta a szerv saját sokéves átlagát."
        if is_unsolved_mode
        else "A buborékdiagram azokat az éveket és kapitányságokat emeli ki, ahol a megoldási arány legalább 2.0 szórással (Z-Score ≤ -2.0) a szerv saját sokéves átlaga alá zuhant."
    )

    # --- 4. Kvadráns mátrix ---
    y_start, y_end = year_range[0], year_range[1]
    mid_split = y_start + (y_end - y_start) // 2

    early_half = filtered[filtered["YEAR"] <= mid_split].groupby("Agency_Clean").agg(Early_Murders=("MRD", "sum"), Early_Cleared=("CLR", "sum")).reset_index()
    late_half = filtered[filtered["YEAR"] > mid_split].groupby("Agency_Clean").agg(Late_Murders=("MRD", "sum"), Late_Cleared=("CLR", "sum")).reset_index()

    quadrant_df = pd.merge(early_half, late_half, on="Agency_Clean", how="inner")
    quadrant_df["Total_Murders"] = quadrant_df["Early_Murders"] + quadrant_df["Late_Murders"]
    quadrant_df["Total_Unsolved"] = (
        (quadrant_df["Early_Murders"] - quadrant_df["Early_Cleared"]).clip(lower=0)
        + (quadrant_df["Late_Murders"] - quadrant_df["Late_Cleared"]).clip(lower=0)
    )

    quadrant_filtered = quadrant_df[quadrant_df["Total_Murders"] >= agency_threshold].copy()
    quadrant_filtered["Early_Rate"] = (quadrant_filtered["Early_Cleared"] / quadrant_filtered["Early_Murders"] * 100).fillna(0).round(1)
    quadrant_filtered["Late_Rate"] = (quadrant_filtered["Late_Cleared"] / quadrant_filtered["Late_Murders"] * 100).fillna(0).round(1)
    quadrant_filtered["Rate_Delta"] = (quadrant_filtered["Late_Rate"] - quadrant_filtered["Early_Rate"]).round(1)

    def assign_archetype(row):
        if row["Early_Rate"] < 60 and row["Late_Rate"] >= 60:
            return "Javuló felderítés (Turnaround)"
        elif row["Early_Rate"] >= 60 and row["Late_Rate"] >= 60:
            return "Stabilan eredményes"
        elif row["Early_Rate"] >= 60 and row["Late_Rate"] < 60:
            return "Visszaeső felderítés"
        else:
            return "Tartósan alacsony hatékonyság"

    quadrant_filtered["Kategória"] = quadrant_filtered.apply(assign_archetype, axis=1)

    color_discrete_map = {
        "Javuló felderítés (Turnaround)": "#4caf50",
        "Stabilan eredményes": "#00B4D8",
        "Visszaeső felderítés": "#FFA726",
        "Tartósan alacsony hatékonyság": "#E04F45",
    }

    fig_quad = go.Figure()
    if not quadrant_filtered.empty:
        for cat_name, cat_color in color_discrete_map.items():
            sub = quadrant_filtered[quadrant_filtered["Kategória"] == cat_name]
            if not sub.empty:
                fig_quad.add_trace(
                    go.Scatter(
                        x=sub["Early_Rate"],
                        y=sub["Late_Rate"],
                        mode="markers",
                        name=cat_name,
                        marker=dict(size=7, color=cat_color, opacity=0.30, line=dict(color=DARK_BG, width=0.4)),
                        customdata=sub[["Agency_Clean", "Kategória", "Rate_Delta", "Total_Murders", "Total_Unsolved"]],
                        hovertemplate=(
                            "<b>Kapitányság: %{customdata[0]}</b><br>Kategória: %{customdata[1]}<br>"
                            f"Korábbi időszak ({y_start}–{mid_split}): %{{x:.1f}}%<br>"
                            f"Későbbi időszak ({mid_split+1}–{y_end}): %{{y:.1f}}%<br>"
                            "Változás mértéke: %{customdata[2]:+.1f}%<br>"
                            "Összes gyilkosság: %{customdata[3]:,} (Megoldatlan: %{customdata[4]:,})<extra></extra>"
                        ),
                    )
                )

        if is_unsolved_mode:
            top_agencies_quad = quadrant_filtered.sort_values(by="Total_Unsolved", ascending=False).head(10).copy()
            spotlight_label = "Top 10 legnagyobb ügyhátralékú szerv"
        else:
            top_agencies_quad = quadrant_filtered.sort_values(by=["Late_Rate", "Total_Murders"], ascending=[True, False]).head(10).copy()
            spotlight_label = "Top 10 legalacsonyabb későbbi rátájú szerv"

        top_agencies_quad["Point_Color"] = top_agencies_quad["Kategória"].map(color_discrete_map)
        fig_quad.add_trace(
            go.Scatter(
                x=top_agencies_quad["Early_Rate"],
                y=top_agencies_quad["Late_Rate"],
                mode="markers+text",
                name=spotlight_label,
                text=top_agencies_quad["Agency_Clean"],
                textposition="top center",
                textfont=dict(size=10, color="#ffffff"),
                marker=dict(size=13, color=top_agencies_quad["Point_Color"], opacity=0.98, line=dict(color="#ffffff", width=1.5)),
                customdata=top_agencies_quad[["Agency_Clean", "Kategória", "Rate_Delta", "Total_Murders", "Total_Unsolved"]],
                hovertemplate=(
                    "<b>Kapitányság: %{customdata[0]}</b><br>Kategória: %{customdata[1]}<br>"
                    f"Korábbi időszak ({y_start}–{mid_split}): %{{x:.1f}}%<br>"
                    f"Későbbi időszak ({mid_split+1}–{y_end}): %{{y:.1f}}%<br>"
                    "Változás mértéke: %{customdata[2]:+.1f}%<br>"
                    "Összes gyilkosság: %{customdata[3]:,} (Megoldatlan: %{customdata[4]:,})<extra></extra>"
                ),
            )
        )

        fig_quad.add_shape(type="line", x0=0, y0=0, x1=100, y1=100, line=dict(color="rgba(255, 255, 255, 0.25)", width=1.4, dash="dot"))
        fig_quad.add_hline(y=60, line_dash="dash", line_color=COLOR_LINE_BENCH, line_width=1.8, annotation_text="60% Benchmark")
        fig_quad.add_vline(x=60, line_dash="dash", line_color=COLOR_LINE_BENCH, line_width=1.8, annotation_text="60% Benchmark")

        total_q = len(quadrant_filtered)
        q_counts = quadrant_filtered["Kategória"].value_counts()
        corner_specs = [
            (2, 104, "left", "Javuló felderítés (Turnaround)", "#4caf50"),
            (98, 104, "right", "Stabilan eredményes", "#00B4D8"),
            (98, -6, "right", "Visszaeső felderítés", "#FFA726"),
            (2, -6, "left", "Tartósan alacsony hatékonyság", "#E04F45"),
        ]
        for cx, cy, xalign, cat_key, ccol in corner_specs:
            cnt = int(q_counts.get(cat_key, 0))
            pct = (cnt / total_q * 100) if total_q > 0 else 0.0
            fig_quad.add_annotation(
                x=cx, y=cy, xanchor=xalign,
                text=f"<b>{cat_key.split(' (')[0]}:</b> {pct:.1f}% ({cnt} szerv)",
                showarrow=False, font=dict(size=11, color=ccol),
            )

        apply_dark_layout(fig_quad, height=600, margin=dict(l=10, r=15, t=85, b=10))
        fig_quad.update_layout(
            title=dict(text=f"Felderítési ráták összehasonlítása az időszak két fele között — Kiemelés: {spotlight_label}", y=0.97, x=0, xanchor="left"),
            xaxis=dict(title=f"Korábbi időszak felderítési aránya ({y_start}–{mid_split}) [%]", range=[-4, 104]),
            yaxis=dict(title=f"Későbbi időszak felderítési aránya ({mid_split+1}–{y_end}) [%]", range=[-10, 109]),
            legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0),
        )
    else:
        fig_quad.add_annotation(text="Nincs elegendő adat mindkét időszakra a kvadráns diagram felrajzolásához.", showarrow=False)
        apply_dark_layout(fig_quad, height=600, show_legend=False)

    quad_caption = (
        f"A kvadráns diagram az időszak két felének felderítési rátáit veti össze. A kiválasztott nézetnek megfelelően ({focus_metric}) "
        "a 10 legkritikusabb kapitányság névvel kiemelve jelenik meg a teljes mezőny (halvány háttérpontok) felett."
    )

    # ügyterhelés, backlog, nyomozói eredményesség szórásdiagram
    workload_title = f"Ügyterhelés és nyomozói eredményesség ({focus_metric})"
    agency_summary = (
        filtered.groupby(["Agency_Clean", "State_Clean", "Region"])
        .agg(Total_Murders=("MRD", "sum"), Total_Cleared=("CLR", "sum"), Unsolved=("Unsolved", "sum"))
        .reset_index()
    )
    agency_summary["Clearance_Rate"] = (
        (agency_summary["Total_Cleared"] / agency_summary["Total_Murders"] * 100)
        .replace([np.inf, -np.inf], np.nan)
        .fillna(0)
        .clip(0, 100)
        .round(1)
    )
    agency_filtered = agency_summary[agency_summary["Total_Murders"] >= agency_threshold].copy()

    scat_color_col = "Unsolved" if is_unsolved_mode else "Clearance_Rate"
    scat_scale = unsolved_color_scale if is_unsolved_mode else clearance_color_scale
    scat_color_label = "Megoldatlan" if is_unsolved_mode else "Ráta (%)"
    scat_range_color = (
        [0, max(10.0, float(agency_filtered["Unsolved"].quantile(0.90)))]
        if is_unsolved_mode and not agency_filtered.empty
        else [0, 100]
    )

    fig_scatter = px.scatter(
        agency_filtered,
        x="Total_Murders",
        y="Clearance_Rate",
        color=scat_color_col,
        color_continuous_scale=scat_scale,
        range_color=scat_range_color,
        hover_name="Agency_Clean",
        log_x=True,
        title=f"Esetszám vs. megoldási ráta — Színezés: {scat_color_label}",
        labels={"Total_Murders": "Regisztrált gyilkosságok (logaritmikus skála)", "Clearance_Rate": "Megoldási arány (%)", "Unsolved": "Megoldatlan"},
    )
    fig_scatter.update_traces(
        marker=dict(size=7.5, opacity=0.72, line=dict(width=0)),
        hovertemplate=(
            "<b>Kapitányság: %{hovertext}</b><br>Állam: %{customdata[0]}<br>Regisztrált gyilkosságok: %{x:,}<br>"
            "Megoldott esetek: %{customdata[2]:,}<br>Megoldatlan ügyek: %{customdata[1]:,}<br>"
            "Megoldási arány: %{y:.1f}%<extra></extra>"
        ),
        customdata=agency_filtered[["State_Clean", "Unsolved", "Total_Cleared"]],
    )

    if len(agency_filtered) >= 10:
        trend_df = agency_filtered.copy()
        trend_df["Log_Bin"] = pd.qcut(trend_df["Total_Murders"], q=min(8, len(trend_df) // 5), duplicates="drop")
        binned_trend = (
            trend_df.groupby("Log_Bin", observed=True)
            .agg(Median_Murders=("Total_Murders", "median"), Median_Rate=("Clearance_Rate", "median"), Agency_Count=("Agency_Clean", "count"))
            .reset_index()
            .sort_values("Median_Murders")
        )
        fig_scatter.add_trace(
            go.Scatter(
                x=binned_trend["Median_Murders"],
                y=binned_trend["Median_Rate"],
                mode="lines+markers",
                name="Sávos medián trend",
                line=dict(color=COLOR_LINE_RATE, width=3.2),
                marker=dict(size=8, color=COLOR_LINE_RATE, line=dict(color=DARK_BG, width=1.4)),
                customdata=binned_trend[["Agency_Count"]],
                hovertemplate="<b>Csoport medián</b><br>Medián esetszám: %{x:,.0f}<br>Medián megoldási arány: %{y:.1f}%<br>Kapitányságok a sávban: %{customdata[0]}<extra></extra>",
            )
        )

    fig_scatter.add_hline(y=60, line_dash="dash", line_color=COLOR_LINE_BENCH, line_width=1.6)
    apply_dark_layout(fig_scatter, height=450, margin=dict(l=10, r=35, t=45, b=10), show_legend=False)
    fig_scatter.update_xaxes(
        tickvals=[30, 50, 100, 250, 500, 1000, 2500, 5000],
        ticktext=["30", "50", "100", "250", "500", "1,000", "2,500", "5,000"],
    )
    workload_scatter_caption = (
        f"A szórásdiagram az esetszám és a megoldási arány összefüggését mutatja ({scat_color_label} szerinti színezéssel), a ciánkék trendvonal pedig a csoportok medián teljesítményét követi."
    )

    if is_unsolved_mode:
        top_rank = agency_summary.sort_values(by="Unsolved", ascending=False).head(10).copy()
        top_rank["Agency_Label"] = top_rank["Agency_Clean"] + " (" + top_rank["State_Clean"] + ")"
        max_x = float(top_rank["Unsolved"].max()) if not top_rank.empty else 100

        fig_backlog = px.bar(
            top_rank,
            x="Unsolved",
            y="Agency_Label",
            text="Unsolved",
            orientation="h",
            title="Legnagyobb lezáratlan ügyhátralékkal bíró kapitányságok (Top 10)",
            labels={"Unsolved": "Megoldatlan ügyek", "Agency_Label": "Kapitányság"},
            color="Unsolved",
            color_continuous_scale=unsolved_color_scale,
        )
        fig_backlog.update_traces(
            texttemplate="%{x:,}",
            textposition="outside",
            cliponaxis=False,
            marker=dict(line=dict(color=DARK_BG, width=0.8)),
            hovertemplate="<b>Kapitányság: %{y}</b><br>Megoldatlan ügyek: %{x:,}<br>Összes eset: %{customdata[0]:,}<br>Megoldási arány: %{customdata[1]:.1f}%<extra></extra>",
            customdata=top_rank[["Total_Murders", "Clearance_Rate"]],
        )
        apply_dark_layout(fig_backlog, height=450, margin=dict(l=10, r=45, t=45, b=10))
        fig_backlog.update_xaxes(range=[0, max_x * 1.18])
        bar_caption = "A vízszintes oszlopdiagram a tíz legnagyobb abszolút számú felderítetlen ügyet felhalmozó rendőri szervet rangsorolja."
    else:
        rank_pool = agency_filtered if not agency_filtered.empty else agency_summary
        top_rank = rank_pool.sort_values(by=["Clearance_Rate", "Total_Murders"], ascending=[True, False]).head(10).copy()
        top_rank["Agency_Label"] = top_rank["Agency_Clean"] + " (" + top_rank["State_Clean"] + ")"
        max_rate = float(top_rank["Clearance_Rate"].max()) if not top_rank.empty else 10

        fig_backlog = px.bar(
            top_rank,
            x="Clearance_Rate",
            y="Agency_Label",
            text="Clearance_Rate",
            orientation="h",
            title=f"Legalacsonyabb felderítési arányú kapitányságok (Top 10, >= {agency_threshold} eset)",
            labels={"Clearance_Rate": "Ráta (%)", "Agency_Label": "Kapitányság"},
            color="Clearance_Rate",
            color_continuous_scale=clearance_color_scale,
            range_color=[0, 100],
        )
        fig_backlog.update_traces(
            texttemplate="%{x:.1f}%",
            textposition="outside",
            cliponaxis=False,
            marker=dict(line=dict(color=DARK_BG, width=0.8)),
            hovertemplate="<b>Kapitányság: %{y}</b><br>Megoldási arány: %{x:.1f}%<br>Összes eset: %{customdata[0]:,}<br>Megoldatlan ügyek: %{customdata[1]:,}<extra></extra>",
            customdata=top_rank[["Total_Murders", "Unsolved"]],
        )
        apply_dark_layout(fig_backlog, height=450, margin=dict(l=10, r=45, t=45, b=10))
        fig_backlog.update_xaxes(range=[0, max(12.0, max_rate * 1.25)])
        bar_caption = f"A vízszintes oszlopdiagram a legalacsonyabb százalékos felderítési rátával működő tíz kapitányságot rangsorolja (legalább {agency_threshold} regisztrált esetnél)."

    fig_backlog.update_yaxes(autorange="reversed")

    # mozgásdiagram
    top_agencies_list = agency_summary.sort_values(by="Total_Murders", ascending=False).head(35)["Agency_Clean"].tolist()
    motion_df = (
        filtered[filtered["Agency_Clean"].isin(top_agencies_list)]
        .groupby(["YEAR", "Agency_Clean", "State_Clean", "Region"])
        .agg(MRD=("MRD", "sum"), CLR=("CLR", "sum"), Unsolved=("Unsolved", "sum"))
        .reset_index()
        .sort_values("YEAR")
    )
    motion_df["Clearance_Rate"] = (
        (motion_df["CLR"] / motion_df["MRD"] * 100)
        .replace([np.inf, -np.inf], np.nan)
        .fillna(0)
        .clip(0, 100)
        .round(1)
    )

    if not motion_df.empty and motion_df["YEAR"].nunique() > 1:
        max_mrd_yr = max(10, float(motion_df["MRD"].max()) * 1.1)
        fig_motion = px.scatter(
            motion_df,
            x="MRD",
            y="Clearance_Rate",
            animation_frame="YEAR",
            animation_group="Agency_Clean",
            size="Unsolved",
            color="Region",
            hover_name="Agency_Clean",
            size_max=40,
            range_x=[0, max_mrd_yr],
            range_y=[-5, 105],
            color_discrete_sequence=["#E04F45", "#00E5FF", "#4caf50", "#FFB300"],
            labels={
                "MRD": "Éves regisztrált gyilkosságok",
                "Clearance_Rate": "Éves felderítési arány (%)",
                "Unsolved": "Megoldatlan ügyek",
                "Region": "Régió",
            },
        )
        fig_motion.add_hline(y=60, line_dash="dash", line_color=COLOR_LINE_BENCH, line_width=1.5)
        apply_dark_layout(fig_motion, height=500, margin=dict(l=15, r=25, t=30, b=20))
    else:
        fig_motion = go.Figure()
        fig_motion.add_annotation(text="Válasszon több éves időszakot az éves animáció lejátszásához.", showarrow=False)
        apply_dark_layout(fig_motion, height=500, show_legend=False)

    # adattábla 
    table_title = f"Részletes nyilvántartás ({focus_metric} szerint rendezve)"
    table_df = filtered.copy()
    table_df["Megoldási arány (%)"] = (
        (table_df["CLR"] / table_df["MRD"] * 100)
        .replace([np.inf, -np.inf], np.nan)
        .fillna(0)
        .clip(0, 100)
        .round(1)
    )
    if is_unsolved_mode:
        table_df = table_df.sort_values(by="Unsolved", ascending=False)
    else:
        table_df = table_df.sort_values(by=["Megoldási arány (%)", "MRD"], ascending=[True, False])

    rename_map = {
        "YEAR": "Év",
        "State": "Állam",
        "County": "Megye",
        "Agency_Clean": "Kapitányság / Település",
        "MRD": "Regisztrált",
        "CLR": "Megoldott",
        "Unsolved": "Megoldatlan",
        "Megoldási arány (%)": "Megoldási arány (%)",
    }
    display_cols = [c for c in rename_map.keys() if c in table_df.columns]
    table_renamed = table_df[display_cols].rename(columns=rename_map)

    dt_columns = [{"name": col, "id": col} for col in table_renamed.columns]
    dt_data = table_renamed.to_dict("records")
    table_caption = f"A táblázat a szűrt rekordok sorait jeleníti meg az adatbázisból a kiválasztott fő metrika ({focus_metric}) szerint rendezve."

    return (
        banner_content,
        ts_title,
        fig_dual,
        ts_caption,
        anom_title,
        fig_spike,
        anom_scatter_caption,
        anom_table,
        fig_quad,
        quad_caption,
        workload_title,
        fig_scatter,
        workload_scatter_caption,
        fig_backlog,
        bar_caption,
        fig_motion,
        table_title,
        dt_data,
        dt_columns,
        table_caption,
    )


if __name__ == "__main__":
    app.run(debug=True)