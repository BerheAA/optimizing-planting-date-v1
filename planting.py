# app.py
# ---------------------------------------------------------
# US Optimal Planting Date Dashboard (ET-based criteria)
# Layout skeleton with dummy data
# ---------------------------------------------------------

import streamlit as st
import pandas as pd
import numpy as np
from datetime import date

# ---------------------------------------------------------
# PAGE CONFIG
# ---------------------------------------------------------
st.set_page_config(
    page_title="US ET-based Optimal Planting Date Dashboard",
    layout="wide",
)

st.title("US Optimal Planting Date Based on ET Criteria")
st.caption("Prototype layout – plug in your climate, ET, and planting-window logic.")


# ---------------------------------------------------------
# HELPER / PLACEHOLDER FUNCTIONS
# (Replace these with your real data + ET computations)
# ---------------------------------------------------------
def get_dummy_location_summary(lat, lon, state, county, crop):
    """Return a placeholder summary dict for the chosen location."""
    return {
        "state": state or "Kansas",
        "county": county or "Riley",
        "lat": lat,
        "lon": lon,
        "crop": crop,
        "recommended_window_start": "April 20",
        "recommended_window_end": "May 05",
        "reliability": 0.78,
        "window_length_days": 15,
    }


def get_dummy_probability_by_doy():
    """Daily probability of meeting ET rule (for DOY)."""
    doy = np.arange(60, 200)  # Mar 1 – mid July (roughly)
    # Dummy bell-shaped probability curve
    probs = np.exp(-0.5 * ((doy - 120) / 15) ** 2)
    probs = probs / probs.max()
    df = pd.DataFrame({"DOY": doy, "probability": probs})
    return df


def get_dummy_calendar_matrix():
    """Return a year-by-DOY matrix where cells show criteria-met (0/1)."""
    years = np.arange(1991, 2021)
    doy = np.arange(60, 200)
    data = np.random.rand(len(years), len(doy)) > 0.3  # random boolean
    df = pd.DataFrame(
        data,
        index=years,
        columns=doy,
    )
    return df


def get_dummy_timeseries():
    """Return daily P and ETo for a single year for plotting."""
    dates = pd.date_range("2020-03-01", "2020-07-15", freq="D")
    n = len(dates)
    eto = 4 + np.sin(np.linspace(0, 3, n))  # mm/day
    precip = np.random.gamma(shape=1.0, scale=2.0, size=n)  # mm/day
    df = pd.DataFrame({"date": dates, "ETo": eto, "P": precip})
    return df


def get_dummy_us_map_layer(crop, et_rule):
    """Return a dummy county-level summary for the US map."""
    # Here you would have FIPS / county centroids etc.
    # For now, create 200 random points.
    n = 200
    lats = np.random.uniform(25, 49, n)
    lons = np.random.uniform(-124, -67, n)
    median_doy = np.random.randint(80, 160, n)
    reliability = np.random.uniform(0.6, 0.95, n)
    df = pd.DataFrame(
        {
            "lat": lats,
            "lon": lons,
            "median_doy": median_doy,
            "reliability": reliability,
            "crop": crop,
            "et_rule": et_rule,
        }
    )
    return df


# ---------------------------------------------------------
# SIDEBAR – USER INPUTS
# ---------------------------------------------------------
st.sidebar.header("Location & Crop Setup")

# Location selection mode
location_mode = st.sidebar.radio(
    "How would you like to choose location?",
    ["Pick on map (coming soon)", "State & County", "Lat/Lon"],
)

state = None
county = None
lat = None
lon = None

if location_mode == "State & County":
    state = st.sidebar.selectbox(
        "State",
        ["", "Kansas", "Nebraska", "Colorado", "Texas", "Iowa", "Nevada"],
        index=1,
    )
    county = st.sidebar.text_input("County (optional)", "Riley")
    # You can later map state+county → centroid lat/lon
    lat = st.sidebar.number_input("Latitude (°N)", 25.0, 50.0, 39.0, step=0.1)
    lon = st.sidebar.number_input("Longitude (°E)", -125.0, -65.0, -96.6, step=0.1)

elif location_mode == "Lat/Lon":
    lat = st.sidebar.number_input("Latitude (°N)", 25.0, 50.0, 39.0, step=0.1)
    lon = st.sidebar.number_input("Longitude (°E)", -125.0, -65.0, -96.6, step=0.1)
    state = st.sidebar.text_input("State (optional)", "Kansas")
    county = st.sidebar.text_input("County (optional)", "Riley")

else:
    # Pick on map mode (for future)
    st.sidebar.info("Map-based selection to be implemented. Using dummy coords.")
    lat = 39.0
    lon = -96.6
    state = "Kansas"
    county = "Riley"

# Crop selection
crop = st.sidebar.selectbox(
    "Crop",
    ["Corn (grain)", "Soybean", "Wheat (winter)", "Sorghum", "Cotton", "Alfalfa"],
    index=0,
)

# Soil settings (simplified)
st.sidebar.subheader("Soil & Water Holding Capacity")
soil_texture = st.sidebar.selectbox(
    "Dominant soil texture",
    ["Loam", "Sandy loam", "Clay loam", "Silt loam"],
)
awc = st.sidebar.slider(
    "Available water capacity (mm/m)",
    min_value=50,
    max_value=250,
    value=150,
    step=10,
)
root_depth = st.sidebar.slider(
    "Effective rooting depth (m)",
    min_value=0.3,
    max_value=2.0,
    value=1.0,
    step=0.1,
)
total_plant_available = awc * root_depth

st.sidebar.markdown(
    f"**Total plant-available water:** ~{total_plant_available:.0f} mm"
)

# Climate period
st.sidebar.subheader("Climate Data Period")
period_option = st.sidebar.selectbox(
    "Baseline period",
    ["1981–2010", "1991–2020", "Custom"],
)

if period_option == "Custom":
    start_year, end_year = st.sidebar.slider(
        "Custom period (years)",
        min_value=1980,
        max_value=date.today().year,
        value=(1990, 2020),
    )
else:
    start_year, end_year = 1981, 2010  # you can parse from label

# ET rule selection
st.sidebar.header("ET-based Planting Rule")

preset_rule = st.sidebar.selectbox(
    "Preset rule",
    [
        "P3 rule: weekly P ≥ 0.5×ETo in 3 of 4 years",
        "Water balance: soil water + P ≥ x% of ETc (20 days)",
        "Frost-safe + ET rule",
        "Custom rule",
    ],
)

if preset_rule == "Custom rule":
    st.sidebar.markdown("**Custom rule builder**")
    window_length = st.sidebar.select_slider(
        "Time window length (days)", options=[7, 10, 14, 20, 30], value=10
    )
    p_over_eto = st.sidebar.slider(
        "P threshold as fraction of ETo",
        min_value=0.2,
        max_value=1.5,
        value=0.5,
        step=0.1,
    )
    reliability_years = st.sidebar.select_slider(
        "Minimum years out of last 5 that must meet criteria",
        options=[2, 3, 4, 5],
        value=3,
    )
    et_rule_description = (
        f"Custom: {window_length}-day window, P ≥ {p_over_eto:.1f}×ETo, "
        f"≥{reliability_years}/5 years"
    )
else:
    # Map preset rules to a simple text description
    et_rule_description = preset_rule

st.sidebar.write("**Selected ET rule:**")
st.sidebar.info(et_rule_description)

# Risk preference
st.sidebar.subheader("Risk Preference")
risk_pref = st.sidebar.radio(
    "Planting strategy",
    ["Risk-averse (later, more reliable)", "Balanced", "Risk-taking (earlier)"],
    index=1,
)

# Button to "run" analysis
run_analysis = st.sidebar.button("Compute Planting Window")


# ---------------------------------------------------------
# MAIN LAYOUT: TABS
# ---------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "Location summary",
        "Calendar & timelines",
        "US map (spatial patterns)",
        "Advanced scenarios",
    ]
)

# ---------------------------------------------------------
# TAB 1 – LOCATION SUMMARY
# ---------------------------------------------------------
with tab1:
    st.subheader("Location-specific Optimal Planting Window")

    if run_analysis:
        loc_summary = get_dummy_location_summary(lat, lon, state, county, crop)
        prob_doy = get_dummy_probability_by_doy()

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric(
                "Recommended Start",
                loc_summary["recommended_window_start"],
            )
        with col2:
            st.metric(
                "Recommended End",
                loc_summary["recommended_window_end"],
            )
        with col3:
            st.metric(
                "Reliability",
                f"{loc_summary['reliability']*100:.0f} %",
            )
        with col4:
            st.metric(
                "Window Length",
                f"{loc_summary['window_length_days']} days",
            )

        st.markdown("### Probability of Meeting ET Rule by Day-of-Year")
        st.line_chart(prob_doy.set_index("DOY"))

        st.markdown("#### Explanation (placeholder)")
        st.info(
            "Based on the selected ET rule and historical climate, the recommended "
            "planting window balances early-season water availability and reliability. "
            "Replace this explanation with your own text driven by real metrics."
        )
    else:
        st.warning("Select inputs in the sidebar and click **Compute Planting Window**.")


# ---------------------------------------------------------
# TAB 2 – CALENDAR & TIMELINES
# ---------------------------------------------------------
with tab2:
    st.subheader("Calendar-style View & Daily P–ETo Timelines")

    if run_analysis:
        calendar_df = get_dummy_calendar_matrix()
        timeseries_df = get_dummy_timeseries()

        st.markdown("### Year-by-Year Calendar of Criteria Satisfaction")
        st.caption(
            "Rows = years; columns = day-of-year. Values indicate whether the ET rule "
            "was satisfied for that day/window. (Dummy random values shown.)"
        )

        # Show a small subset for readability
        st.dataframe(calendar_df.iloc[:10, :20])

        st.markdown("### Example Year – Daily Precipitation & ETo")
        st.caption("Dummy data for one year. Replace with your computed P and ETo.")

        col_ts1, col_ts2 = st.columns(2)
        with col_ts1:
            st.line_chart(
                timeseries_df.set_index("date")[["ETo"]],
                height=250,
            )
            st.caption("Daily reference ET (ETo)")

        with col_ts2:
            st.bar_chart(
                timeseries_df.set_index("date")[["P"]],
                height=250,
            )
            st.caption("Daily precipitation (P)")

        st.markdown("#### Future enhancement ideas")
        st.markdown(
            "- Add a heatmap for the full year-by-year calendar.\n"
            "- Overlay recommended planting window on the time-series plots.\n"
            "- Allow clicking on a specific year to zoom into that year’s weather."
        )
    else:
        st.warning("Run the analysis first to see calendar and timelines.")


# ---------------------------------------------------------
# TAB 3 – US MAP (SPATIAL PATTERNS)
# ---------------------------------------------------------
with tab3:
    st.subheader("US Spatial Patterns of Optimal Planting Date")

    map_col1, map_col2 = st.columns([3, 1])
    with map_col1:
        st.markdown("### Median Optimal Planting Date (Dummy Points)")

        # Dummy map points
        us_map_df = get_dummy_us_map_layer(crop, et_rule_description)

        st.map(
            us_map_df[["lat", "lon"]],
            zoom=3,
        )

    with map_col2:
        st.markdown("#### Map Filters (placeholder)")
        min_reliability = st.slider(
            "Minimum reliability (%)",
            min_value=50,
            max_value=95,
            value=70,
            step=5,
        )
        st.write(
            "In your real app, filter counties/grid-cells where the probability "
            f"of meeting the ET rule is at least **{min_reliability}%**."
        )

        st.markdown("#### Example county-level summary (dummy)")
        st.dataframe(us_map_df[["median_doy", "reliability"]].head(10))

    st.info(
        "Replace this dummy map with a county- or grid-level choropleth of median "
        "optimal planting date and/or planting window length."
    )


# ---------------------------------------------------------
# TAB 4 – ADVANCED SCENARIOS
# ---------------------------------------------------------
with tab4:
    st.subheader("Advanced: Climate Change & Yield Response (Skeleton)")

    scenario = st.radio(
        "Scenario",
        ["Historical baseline", "Future climate (2040–2069, SSP585)"],
    )

    st.markdown(
        "This tab is a placeholder for:\n"
        "- Comparing historical vs future shifts in the optimal planting window.\n"
        "- Linking ET-based planting windows to simulated/ML yield response.\n"
    )

    st.markdown("### Planting Date Shift (dummy illustration)")
    dummy_shift_df = pd.DataFrame(
        {
            "Period": ["Historical", "Future"],
            "Median_DOY": [120, 112],  # e.g. 8-day earlier planting
        }
    )
    st.bar_chart(dummy_shift_df.set_index("Period"))

    st.markdown("### Yield vs Planting Date (dummy illustration)")
    doy_range = np.arange(90, 160)
    yields = -0.002 * (doy_range - 120) ** 2 + 10  # simple parabola

    yield_df = pd.DataFrame({"DOY": doy_range, "Yield": yields})
    st.line_chart(yield_df.set_index("DOY"))

    st.caption(
        "In the full implementation, this curve would be driven by APSIM/DSSAT/ML "
        "yield simulations across planting dates and climate realizations."
    )


# ---------------------------------------------------------
# FOOTER / DEBUG
# ---------------------------------------------------------
st.sidebar.markdown("---")
st.sidebar.caption("Prototype skeleton – replace dummy data with real ET logic.")
