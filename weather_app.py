
import streamlit as st
import pandas as pd
import plotly.express as px
import requests
from datetime import date, timedelta

st.set_page_config(
    page_title="Indian Weather Analysis",
    page_icon="🌦️",
    layout="wide"
)

st.title("🌦️ Indian Weather and Rainfall Analysis")
st.write("Live weather data and rainfall analysis for Indian cities.")

# Find city coordinates
def get_city(city):
    url = "https://geocoding-api.open-meteo.com/v1/search"
    response = requests.get(
        url,
        params={
            "name": city,
            "count": 10,
            "language": "en",
            "format": "json"
        },
        timeout=20
    )
    response.raise_for_status()
    results = response.json().get("results", [])
    indian = [p for p in results if p.get("country_code") == "IN"]
    return indian or results


# Get current weather and forecast
def get_weather(lat, lon):
    url = "https://api.open-meteo.com/v1/forecast"
    response = requests.get(
        url,
        params={
            "latitude": lat,
            "longitude": lon,
            "current": (
                "temperature_2m,relative_humidity_2m,"
                "apparent_temperature,precipitation,rain,"
                "weather_code,wind_speed_10m"
            ),
            "daily": (
                "temperature_2m_max,temperature_2m_min,"
                "precipitation_sum,rain_sum,"
                "precipitation_probability_max"
            ),
            "forecast_days": 7,
            "timezone": "auto"
        },
        timeout=25
    )
    response.raise_for_status()
    return response.json()


# Get historical rainfall data
def get_history(lat, lon, start, end):
    url = "https://archive-api.open-meteo.com/v1/archive"
    response = requests.get(
        url,
        params={
            "latitude": lat,
            "longitude": lon,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "daily": (
                "temperature_2m_max,temperature_2m_min,"
                "precipitation_sum,rain_sum"
            ),
            "timezone": "auto"
        },
        timeout=30
    )
    response.raise_for_status()
    return response.json()


def describe_weather(code):
    descriptions = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Heavy drizzle",
        61: "Light rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Light snow",
        73: "Moderate snow",
        75: "Heavy snow",
        80: "Rain showers",
        81: "Moderate rain showers",
        82: "Heavy rain showers",
        95: "Thunderstorm",
        96: "Thunderstorm with hail",
        99: "Heavy thunderstorm"
    }
    return descriptions.get(code, "Conditions unavailable")


# Sidebar
st.sidebar.header("📍 Select City")
city = st.sidebar.text_input("Enter an Indian city", "Jaipur")
search = st.sidebar.button("Get Weather", type="primary")

if "city" not in st.session_state:
    st.session_state.city = "Jaipur"

if search:
    st.session_state.city = city.strip() or "Jaipur"

try:
    places = get_city(st.session_state.city)

    if not places:
        st.error("City not found. Try Jaipur, Patna, Delhi or Mumbai.")
        st.stop()

    place = places[0]

    # Allow selection if multiple matching cities exist
    if len(places) > 1:
        labels = [
            f"{p.get('name', '')}, {p.get('admin1', '')}, "
            f"{p.get('country', '')}"
            for p in places
        ]
        choice = st.selectbox(
            "Choose your location",
            range(len(places)),
            format_func=lambda i: labels[i]
        )
        place = places[choice]

    weather = get_weather(
        place["latitude"],
        place["longitude"]
    )

    current = weather["current"]

    st.subheader(
        f"{place.get('name', '')}, "
        f"{place.get('admin1', '')}, "
        f"{place.get('country', '')}"
    )

    st.caption(f"Local time: {current.get('time', 'Unavailable')}")

    # Current weather cards
    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric(
        "Temperature",
        f"{current.get('temperature_2m', '—')} °C"
    )
    c2.metric(
        "Feels Like",
        f"{current.get('apparent_temperature', '—')} °C"
    )
    c3.metric(
        "Humidity",
        f"{current.get('relative_humidity_2m', '—')}%"
    )
    c4.metric(
        "Rainfall Now",
        f"{current.get('rain', 0)} mm"
    )
    c5.metric(
        "Wind Speed",
        f"{current.get('wind_speed_10m', '—')} km/h"
    )

    st.info(
        "Current Conditions: "
        + describe_weather(current.get("weather_code"))
    )

    # Forecast section
    st.header("📅 7-Day Weather Forecast")

    daily = weather["daily"]

    forecast = pd.DataFrame({
        "Date": pd.to_datetime(daily["time"]),
        "Maximum Temperature (°C)": daily["temperature_2m_max"],
        "Minimum Temperature (°C)": daily["temperature_2m_min"],
        "Rainfall (mm)": daily["rain_sum"],
        "Rain Probability (%)": daily["precipitation_probability_max"]
    })

    left, right = st.columns(2)

    with left:
        fig = px.line(
            forecast,
            x="Date",
            y=[
                "Maximum Temperature (°C)",
                "Minimum Temperature (°C)"
            ],
            markers=True,
            title="Temperature Forecast"
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        fig = px.bar(
            forecast,
            x="Date",
            y="Rainfall (mm)",
            title="Forecast Rainfall",
            hover_data=["Rain Probability (%)"]
        )
        st.plotly_chart(fig, use_container_width=True)

    st.dataframe(forecast, use_container_width=True, hide_index=True)

    # Historical rainfall section
    st.header("📊 Historical Rainfall Analysis")
    st.write("Analyze daily rainfall for a selected historical period.")

    today = date.today()
    latest = today - timedelta(days=5)

    col1, col2 = st.columns(2)

    with col1:
        start_date = st.date_input(
            "Start Date",
            value=latest - timedelta(days=29),
            max_value=latest
        )

    with col2:
        end_date = st.date_input(
            "End Date",
            value=latest,
            min_value=start_date,
            max_value=latest
        )

    if start_date > end_date:
        st.warning("Start date must not be after end date.")

    elif (end_date - start_date).days > 365:
        st.warning("Please select a period of 366 days or less.")

    else:
        history = get_history(
            place["latitude"],
            place["longitude"],
            start_date,
            end_date
        )

        hist = history.get("daily", {})

        df = pd.DataFrame({
            "Date": pd.to_datetime(hist.get("time", [])),
            "Maximum Temperature (°C)": hist.get(
                "temperature_2m_max", []
            ),
            "Minimum Temperature (°C)": hist.get(
                "temperature_2m_min", []
            ),
            "Rainfall (mm)": hist.get(
                "rain_sum",
                hist.get("precipitation_sum", [])
            )
        })

        if df.empty:
            st.warning("No historical data available for this period.")

        else:
            rainfall = df["Rainfall (mm)"].fillna(0)

            a, b, c = st.columns(3)

            a.metric(
                "Total Rainfall",
                f"{rainfall.sum():.2f} mm"
            )

            b.metric(
                "Average Daily Rainfall",
                f"{rainfall.mean():.2f} mm"
            )

            c.metric(
                "Rainy Days",
                str((rainfall > 0).sum())
            )

            fig = px.bar(
                df,
                x="Date",
                y="Rainfall (mm)",
                title="Daily Historical Rainfall"
            )
            st.plotly_chart(fig, use_container_width=True)

            df["Month"] = df["Date"].dt.to_period("M").astype(str)

            monthly = df.groupby(
                "Month", as_index=False
            )["Rainfall (mm)"].sum()

            fig = px.bar(
                monthly,
                x="Month",
                y="Rainfall (mm)",
                title="Monthly Rainfall Comparison"
            )
            st.plotly_chart(fig, use_container_width=True)

            st.subheader("Historical Weather Dataset")
            st.dataframe(df, use_container_width=True, hide_index=True)

            st.download_button(
                "⬇️ Download CSV",
                data=df.to_csv(index=False).encode("utf-8"),
                file_name="weather_rainfall_data.csv",
                mime="text/csv"
            )

except requests.RequestException:
    st.error(
        "Unable to fetch weather data. "
        "Check your internet connection and try again."
    )

except (KeyError, ValueError, TypeError) as error:
    st.error(f"Unexpected data error: {error}")

st.divider()
st.caption(
    "Academic project | Data provided by Open-Meteo. "
    "Forecasts and historical data are subject to API availability."
)
