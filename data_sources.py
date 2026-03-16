import requests
import pandas as pd
import feedparser
import streamlit as st

@st.cache_data(ttl=3600)
def get_all_countries_covid():
    url = "https://disease.sh/v3/covid-19/countries"
    try:
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        data = r.json()
        rows = []
        for d in data:
            rows.append({
                "country": d.get("country", ""),
                "iso3": d.get("countryInfo", {}).get("iso3", ""),
                "lat": d.get("countryInfo", {}).get("lat", 0),
                "lon": d.get("countryInfo", {}).get("long", 0),
                "cases": d.get("cases", 0),
                "deaths": d.get("deaths", 0),
                "recovered": d.get("recovered", 0),
                "active": d.get("active", 0),
                "critical": d.get("critical", 0),
                "cases_per_million": d.get("casesPerOneMillion", 0),
                "deaths_per_million": d.get("deathsPerOneMillion", 0),
                "tests": d.get("tests", 0),
                "population": d.get("population", 0),
            })
        return pd.DataFrame(rows)
    except Exception as e:
        st.error(f"disease.sh error: {e}")
        return pd.DataFrame()

@st.cache_data(ttl=3600)
def get_historical_covid(country="all", days=120):
    url = f"https://disease.sh/v3/covid-19/historical/{country}?lastdays={days}"
    try:
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        data = r.json()
        if country == "all":
            timeline = data.get("cases", {})
            deaths_t = data.get("deaths", {})
        else:
            timeline = data.get("timeline", {}).get("cases", {})
            deaths_t = data.get("timeline", {}).get("deaths", {})
        df = pd.DataFrame({
            "date": list(timeline.keys()),
            "cases": list(timeline.values()),
            "deaths": list(deaths_t.values()),
        })
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date")
        df["new_cases"] = df["cases"].diff().fillna(0).clip(lower=0).astype(int)
        df["new_deaths"] = df["deaths"].diff().fillna(0).clip(lower=0).astype(int)
        return df
    except Exception as e:
        st.error(f"Historical data error: {e}")
        return pd.DataFrame()

@st.cache_data(ttl=86400)
def get_who_gho_data(indicator_code="WHOSIS_000001", country_code=None, limit=100):
    base = "https://ghoapi.azureedge.net/api"
    url = f"{base}/{indicator_code}?$top={limit}"
    if country_code:
        url += f"&$filter=SpatialDim eq '{country_code}'"
    try:
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        items = r.json().get("value", [])
        if not items:
            return pd.DataFrame()
        df = pd.DataFrame(items)
        keep = [c for c in ["SpatialDim", "TimeDim", "NumericValue", "Dim1"] if c in df.columns]
        df = df[keep].rename(columns={
            "SpatialDim": "country_code",
            "TimeDim": "year",
            "NumericValue": "value",
            "Dim1": "sex"
        })
        df = df.dropna(subset=["value"])
        df["year"] = pd.to_numeric(df["year"], errors="coerce")
        return df.sort_values("year", ascending=False)
    except Exception as e:
        st.error(f"WHO GHO error: {e}")
        return pd.DataFrame()

@st.cache_data(ttl=86400)
def get_who_indicators_list():
    return {
        "Life Expectancy at Birth": "WHOSIS_000001",
        "Obesity Prevalence (BMI ≥ 30)": "NCD_BMI_30C",
        "Mortality from CVD / Cancer / Diabetes": "MORT_100",
        "Malaria incidence (per 1000)": "MALARIA_EST_INCIDENCE",
        "TB Incidence (per 100k)": "MDG_0000000020",
        "HIV Prevalence (adults 15-49%)": "MDG_0000000029",
        "Cholera cases": "CHOLERA_0000000001",
    }

@st.cache_data(ttl=1800)
def get_promed_alerts(max_items=20):
    url = "https://promedmail.org/feed/"
    try:
        feed = feedparser.parse(url)
        alerts = []
        for entry in feed.entries[:max_items]:
            alerts.append({
                "title": entry.get("title", "No title"),
                "published": entry.get("published", ""),
                "summary": entry.get("summary", "")[:300] + "...",
                "link": entry.get("link", ""),
            })
        return pd.DataFrame(alerts)
    except Exception as e:
        st.error(f"ProMED error: {e}")
        return pd.DataFrame()

@st.cache_data(ttl=86400)
def get_cdc_disease_data(limit=500):
    url = "https://data.cdc.gov/resource/g4ie-h725.json"
    params = {"$limit": limit, "$order": "yearstart DESC"}
    try:
        r = requests.get(url, params=params, timeout=20)
        r.raise_for_status()
        data = r.json()
        if not data:
            return pd.DataFrame()
        df = pd.DataFrame(data)
        cols = [c for c in ["locationdesc", "yearstart", "topic", "question", "datavalue", "datavalueunit"] if c in df.columns]
        df = df[cols].rename(columns={
            "locationdesc": "state",
            "yearstart": "year",
            "topic": "disease_topic",
            "question": "indicator",
            "datavalue": "value",
            "datavalueunit": "unit",
        })
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        return df.dropna(subset=["value"])
    except Exception as e:
        st.error(f"CDC error: {e}")
        return pd.DataFrame()