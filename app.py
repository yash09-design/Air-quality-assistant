import streamlit as st
import requests
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Urban Air Quality Assistant",
    page_icon="🌍",
    layout="wide",
)

CITIES = {
    "Bengaluru": (12.9716, 77.5946),
    "Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777),
    "Chennai": (13.0827, 80.2707),
    "Kolkata": (22.5726, 88.3639),
    "Hyderabad": (17.3850, 78.4867),
    "Pune": (18.5204, 73.8567),
    "Ahmedabad": (23.0225, 72.5714),
    "Jaipur": (26.9124, 75.7873),
    "Lucknow": (26.8467, 80.9462),
}


def classify_aqi(aqi):
    if aqi is None:
        return "Unavailable", "⚪"
    if aqi <= 50:
        return "Good", "🟢"
    if aqi <= 100:
        return "Moderate", "🟡"
    if aqi <= 150:
        return "Unhealthy for Sensitive Groups", "🟠"
    if aqi <= 200:
        return "Unhealthy", "🔴"
    if aqi <= 300:
        return "Very Unhealthy", "🟣"
    return "Hazardous", "🟤"


def recommendations(aqi):
    if aqi is None:
        return ["Air-quality information is currently unavailable."]
    if aqi <= 50:
        return [
            "Air quality is generally good.",
            "Normal outdoor activities are generally suitable.",
        ]
    if aqi <= 100:
        return [
            "Air quality is generally acceptable.",
            "Sensitive individuals should monitor how they feel outdoors.",
        ]
    if aqi <= 150:
        return [
            "Sensitive individuals should consider reducing prolonged outdoor exertion.",
            "Monitor local air-quality updates.",
        ]
    if aqi <= 200:
        return [
            "Consider reducing prolonged outdoor activities.",
            "Sensitive individuals should take extra precautions.",
        ]
    return [
        "Reduce prolonged outdoor exertion where possible.",
        "Follow local public-health guidance.",
        "Continue monitoring air-quality updates.",
    ]


@st.cache_data(ttl=1800)
def fetch_air_quality(city):
    latitude, longitude = CITIES[city]
    url = "https://air-quality-api.open-meteo.com/v1/air-quality"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": (
            "us_aqi,pm10,pm2_5,carbon_monoxide,"
            "nitrogen_dioxide,sulphur_dioxide,ozone"
        ),
        "hourly": (
            "us_aqi,pm2_5,pm10,nitrogen_dioxide,"
            "ozone,sulphur_dioxide"
        ),
        "forecast_days": 3,
        "timezone": "auto",
    }
    response = requests.get(url, params=params, timeout=25)
    response.raise_for_status()
    return response.json()


st.title("🌍 Urban Air Quality Assistant")
st.markdown("#### Urban pollution monitoring, pollutant analysis and forecast")
st.caption("Explore model-estimated air quality for selected cities.")
st.divider()

with st.sidebar:
    st.header("⚙️ Settings")
    selected_city = st.selectbox("Select a city", list(CITIES.keys()))
    if st.button("🔄 Refresh data", use_container_width=True):
        fetch_air_quality.clear()
        st.rerun()
    st.divider()
    st.info("Data provider: Open-Meteo Air Quality API")

try:
    with st.spinner(f"Fetching air-quality data for {selected_city}..."):
        data = fetch_air_quality(selected_city)

    current = data.get("current", {})
    hourly = data.get("hourly", {})
    aqi = current.get("us_aqi")

    if aqi is None:
        st.warning("Current AQI is unavailable for this location right now.")
        st.stop()

    status, icon = classify_aqi(aqi)

    st.subheader(f"📍 Current air quality — {selected_city}")
    st.caption(f"Model timestamp: {current.get('time', 'Unavailable')}")

    metric1, metric2, metric3 = st.columns(3)
    metric1.metric("US AQI", round(aqi))
    metric2.metric("Air-quality category", status)
    pm25 = current.get("pm2_5")
    metric3.metric("PM2.5", f"{pm25:.2f} µg/m³" if pm25 is not None else "N/A")

    st.markdown(f"## {icon} {status}")
    st.divider()

    st.subheader("🧪 Pollutant analysis")
    pollutant_values = [
        ("PM2.5", current.get("pm2_5")),
        ("PM10", current.get("pm10")),
        ("Carbon monoxide", current.get("carbon_monoxide")),
        ("Nitrogen dioxide", current.get("nitrogen_dioxide")),
        ("Sulphur dioxide", current.get("sulphur_dioxide")),
        ("Ozone", current.get("ozone")),
    ]

    columns = st.columns(3)
    for index, (label, value) in enumerate(pollutant_values):
        display_value = f"{value:.2f}" if value is not None else "Unavailable"
        columns[index % 3].metric(label, display_value)

    st.caption(
        "Gas concentrations are shown in the units supplied by the API; "
        "particulate matter is generally reported in µg/m³."
    )
    st.divider()

    st.subheader("📈 Three-day hourly forecast")
    forecast = pd.DataFrame({
        "Time": hourly.get("time", []),
        "US AQI": hourly.get("us_aqi", []),
        "PM2.5": hourly.get("pm2_5", []),
        "PM10": hourly.get("pm10", []),
    })

    if not forecast.empty:
        forecast["Time"] = pd.to_datetime(forecast["Time"])
        aqi_chart = px.line(
            forecast,
            x="Time",
            y="US AQI",
            markers=True,
            title="Hourly US AQI forecast",
            template="plotly_white",
        )
        aqi_chart.update_layout(hovermode="x unified")
        st.plotly_chart(aqi_chart, use_container_width=True)

        particulate_chart = px.line(
            forecast,
            x="Time",
            y=["PM2.5", "PM10"],
            title="Particulate matter forecast",
            template="plotly_white",
        )
        particulate_chart.update_layout(hovermode="x unified")
        st.plotly_chart(particulate_chart, use_container_width=True)

        with st.expander("View forecast data"):
            st.dataframe(forecast, use_container_width=True)
    else:
        st.info("Forecast data is currently unavailable.")

    st.divider()
    st.subheader("🤖 Air Quality Assistant")
    question = st.text_input(
        "Ask about the current air quality",
        placeholder="Example: What does this AQI mean?",
    )

    if st.button("Analyze", type="primary"):
        if not question.strip():
            st.warning("Enter a question first.")
        else:
            st.markdown(
                f"For **{selected_city}**, the current model-estimated "
                f"US AQI is **{round(aqi)} ({status})**."
            )
            st.markdown("**General guidance**")
            for item in recommendations(aqi):
                st.write(f"- {item}")
            st.caption(
                "This assistant currently provides rule-based guidance, "
                "not free-form AI-generated answers."
            )

    st.divider()
    st.subheader("📥 Export forecast")
    if not forecast.empty:
        csv_data = forecast.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download CSV report",
            data=csv_data,
            file_name=f"{selected_city.lower()}_air_quality_forecast.csv",
            mime="text/csv",
        )

    st.divider()
    st.caption(
        "Built with Streamlit, Python, Pandas and Plotly. "
        "Air-quality values are model-based estimates from Open-Meteo/CAMS, "
        "not official CPCB monitoring-station readings. US AQI is used."
    )

except requests.exceptions.RequestException as error:
    st.error(f"Could not retrieve air-quality data: {error}")
except (KeyError, TypeError, ValueError) as error:
    st.error(f"The API returned unexpected data: {error}")
except Exception as error:
    st.error(f"An unexpected error occurred: {error}")
