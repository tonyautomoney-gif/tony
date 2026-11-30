#!/usr/bin/env python3
"""Fetch Open-Meteo weather and air-quality data for Tony's dashboard."""
import json
import os
import tempfile
import urllib.request

LAT, LON = 21.0285, 105.8542
BASE = "https://api.open-meteo.com/v1/forecast"
AIR = "https://air-quality-api.open-meteo.com/v1/air-quality"

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "TonyWeatherUpdater/1.0"})
    with urllib.request.urlopen(req, timeout=25) as response:
        if response.status != 200:
            raise RuntimeError("HTTP %s from weather provider" % response.status)
        return json.loads(response.read().decode("utf-8"))

def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".weather-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

forecast_url = (BASE + "?latitude=%s&longitude=%s&current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m,wind_direction_10m,surface_pressure&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,uv_index_max,sunrise,sunset&timezone=Asia%%2FBangkok&forecast_days=6" % (LAT, LON))
air_url = (AIR + "?latitude=%s&longitude=%s&current=us_aqi,pm2_5&hourly=us_aqi,pm2_5&timezone=Asia%%2FBangkok&forecast_days=7" % (LAT, LON))
forecast = fetch(forecast_url)
air = fetch(air_url)
if not forecast.get("current") or not forecast.get("daily"):
    raise RuntimeError("Forecast response is incomplete")
if not air.get("current") or not air.get("hourly") or "time" not in air["hourly"]:
    raise RuntimeError("Air-quality forecast response is incomplete")
for variable in ("us_aqi", "pm2_5"):
    if variable not in air["current"] or variable not in air["hourly"]:
        raise RuntimeError("Air-quality response is missing %s" % variable)
    if len(air["hourly"]["time"]) != len(air["hourly"][variable]):
        raise RuntimeError("Air-quality timestamps and %s values do not match" % variable)
write_json("data/forecast.json", forecast)
write_json("data/air-quality.json", air)
# Report coverage independently so missing values are visible in Actions logs.
for variable, label in (("us_aqi", "AQI"), ("pm2_5", "PM2.5")):
    dates = sorted({str(t)[:10] for t, v in zip(air["hourly"]["time"], air["hourly"][variable]) if v is not None})
    print("%s forecast dates actually returned (%d): %s" % (label, len(dates), ", ".join(dates) if dates else "none"))
print("Current AQI: %s | Current PM2.5: %s ug/m3" % (air["current"].get("us_aqi"), air["current"].get("pm2_5")))
print("Weather, UV, AQI and PM2.5 data updated successfully")
