import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from data_sources import (
    get_all_countries_covid, get_historical_covid,
    get_who_gho_data, get_who_indicators_list,
    get_promed_alerts, get_cdc_disease_data,
)

st.set_page_config(page_title="MedFusion — Disease Surveillance", page_icon="🦠", layout="wide")

st.markdown("""
<style>
.alert-card { background:#1c1c2e; border-left:4px solid #e05252; padding:10px 14px; border-radius:6px; margin-bottom:10px; }
.alert-title { font-weight:bold; font-size:14px; color:#ff6b6b; }
.alert-meta { font-size:12px; color:#888; margin-top:2px; }
.alert-summary { font-size:13px; color:#ccc; margin-top:6px; }
</style>
""", unsafe_allow_html=True)

st.markdown("# 🦠 MedFusion — Disease Surveillance Dashboard")
st.markdown("**Real-time global disease intelligence** · Sources: disease.sh · WHO GHO · ProMED · CDC")
st.markdown("---")

with st.sidebar:
    st.markdown("## 🔍 Query Interface")
    query_mode = st.radio("Query by:", ["Disease / Outbreak", "Region / Country"])
    if query_mode == "Disease / Outbreak":
        disease_choice = st.selectbox("Select disease:", ["COVID-19", "Influenza", "Tuberculosis (TB)", "Malaria", "HIV/AIDS", "Cholera"])
    else:
        country_input = st.text_input("Country name:", value="India")
    time_range = st.slider("Historical time range (days):", 30, 365, 120)
    st.markdown("---")
    st.markdown("**Data sources active:**")
    for src in ["disease.sh ✅", "WHO GHO ✅", "ProMED RSS ✅", "CDC Open Data ✅"]:
        st.markdown(f"`{src}`")

with st.spinner("Fetching live surveillance data..."):
    country_df = get_all_countries_covid()
    who_indicators = get_who_indicators_list()
    promed_df = get_promed_alerts(max_items=15)
    cdc_df = get_cdc_disease_data(limit=300)

st.markdown("## 📊 Global Snapshot")
if not country_df.empty:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("🌍 Countries", f"{len(country_df)}")
    c2.metric("📈 Total Cases", f"{int(country_df['cases'].sum()):,}")
    c3.metric("💀 Deaths", f"{int(country_df['deaths'].sum()):,}")
    c4.metric("💚 Recovered", f"{int(country_df['recovered'].sum()):,}")
    c5.metric("🔴 Active", f"{int(country_df['active'].sum()):,}")

st.markdown("---")
st.markdown("## 🗺️ Global Disease Map")
if not country_df.empty:
    map_metric = st.selectbox("Map color metric:", ["cases_per_million", "deaths_per_million", "active", "cases"],
        format_func=lambda x: {"cases_per_million":"Cases per Million","deaths_per_million":"Deaths per Million","active":"Active Cases","cases":"Total Cases"}.get(x,x))
    fig_map = px.choropleth(country_df[country_df["iso3"] != ""], locations="iso3", color=map_metric,
        hover_name="country", hover_data={"cases":":,","deaths":":,","active":":,","iso3":False},
        color_continuous_scale="Reds", template="plotly_dark")
    fig_map.update_layout(geo=dict(showframe=False, projection_type="natural earth"), height=480, margin=dict(l=0,r=0,t=10,b=0))
    st.plotly_chart(fig_map, use_container_width=True)
    st.caption("📡 Source: disease.sh")

st.markdown("---")
st.markdown("## 📈 Outbreak Trend Analysis")
col_trend, col_dist = st.columns([2, 1])

with col_trend:
    country_for_trend = st.text_input("Country for trend (or 'all' for global):", value="all")
    with st.spinner("Loading historical data..."):
        hist_df = get_historical_covid(country=country_for_trend.lower().replace(" ", "-"), days=time_range)
    if not hist_df.empty:
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Bar(x=hist_df["date"], y=hist_df["new_cases"], name="New Cases", marker_color="#5bc8ff", opacity=0.7))
        fig_trend.add_trace(go.Scatter(x=hist_df["date"], y=hist_df["new_cases"].rolling(7).mean(), name="7-Day Avg", line=dict(color="#00d4aa", width=2)))
        fig_trend.update_layout(template="plotly_dark", height=320, margin=dict(l=0,r=0,t=20,b=0))
        st.plotly_chart(fig_trend, use_container_width=True)
        st.caption("📡 Source: disease.sh historical API")

with col_dist:
    st.markdown("#### Top 10 by Cases")
    if not country_df.empty:
        top10 = country_df.nlargest(10, "cases")[["country","cases","deaths"]].reset_index(drop=True)
        fig_bar = px.bar(top10, x="cases", y="country", orientation="h", color="deaths",
            color_continuous_scale="Oranges", template="plotly_dark")
        fig_bar.update_layout(height=320, margin=dict(l=0,r=0,t=10,b=0), yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig_bar, use_container_width=True)

st.markdown("---")
st.markdown("## 🏥 WHO Global Health Indicators")
col_who1, col_who2 = st.columns(2)
with col_who1:
    selected_indicator_name = st.selectbox("WHO Indicator:", list(who_indicators.keys()))
    indicator_code = who_indicators[selected_indicator_name]
    with st.spinner("Fetching WHO data..."):
        who_df = get_who_gho_data(indicator_code=indicator_code, limit=200)
    if not who_df.empty:
        yearly = who_df.groupby("year")["value"].mean().reset_index()
        yearly = yearly[yearly["year"] > 2000]
        fig_who = px.line(yearly, x="year", y="value", title=f"{selected_indicator_name} — Global Trend",
            template="plotly_dark", markers=True, color_discrete_sequence=["#00d4aa"])
        fig_who.update_layout(height=300, margin=dict(l=0,r=0,t=40,b=0))
        st.plotly_chart(fig_who, use_container_width=True)
        st.caption("📡 Source: WHO GHO OData API")
with col_who2:
    if not who_df.empty:
        latest_year = int(who_df["year"].max())
        latest = who_df[who_df["year"] == latest_year].sort_values("value", ascending=False).head(15)
        if not latest.empty:
            fig_who2 = px.bar(latest, x="country_code", y="value", title=f"Country Comparison ({latest_year})",
                template="plotly_dark", color="value", color_continuous_scale="Teal")
            fig_who2.update_layout(height=300, margin=dict(l=0,r=0,t=40,b=0))
            st.plotly_chart(fig_who2, use_container_width=True)

st.markdown("---")
st.markdown("## 🚨 Live Outbreak Alerts — ProMED")
if not promed_df.empty:
    cols_alert = st.columns(2)
    for i, (_, row) in enumerate(promed_df.iterrows()):
        with cols_alert[i % 2]:
            st.markdown(f"""<div class="alert-card">
                <div class="alert-title">⚠️ {row['title']}</div>
                <div class="alert-meta">{row['published']}</div>
                <div class="alert-summary">{row['summary']}</div>
                <a href="{row['link']}" target="_blank" style="color:#5bc8ff;font-size:12px;">Read full report →</a>
            </div>""", unsafe_allow_html=True)
    st.caption("📡 Source: ProMED RSS Feed")
else:
    st.info("ProMED feed unavailable.")

st.markdown("---")
st.markdown("## 🇺🇸 CDC — Chronic Disease Indicators")
if not cdc_df.empty:
    topics = sorted(cdc_df["disease_topic"].dropna().unique().tolist())
    selected_topic = st.selectbox("CDC Disease Topic:", topics[:20])
    topic_df = cdc_df[cdc_df["disease_topic"] == selected_topic]
    if not topic_df.empty:
        col_cdc1, col_cdc2 = st.columns([2,1])
        with col_cdc1:
            yearly_cdc = topic_df.groupby("year")["value"].mean().reset_index()
            yearly_cdc["year"] = pd.to_numeric(yearly_cdc["year"], errors="coerce")
            yearly_cdc = yearly_cdc.dropna().sort_values("year")
            fig_cdc = px.area(yearly_cdc, x="year", y="value", title=f"{selected_topic} — US Trend",
                template="plotly_dark", color_discrete_sequence=["#ff6b6b"])
            fig_cdc.update_layout(height=280, margin=dict(l=0,r=0,t=40,b=0))
            st.plotly_chart(fig_cdc, use_container_width=True)
        with col_cdc2:
            state_df = topic_df.groupby("state")["value"].mean().reset_index().sort_values("value", ascending=False).head(10)
            fig_states = px.bar(state_df, x="value", y="state", orientation="h",
                template="plotly_dark", title="Top 10 States", color_discrete_sequence=["#ff6b6b"])
            fig_states.update_layout(height=280, margin=dict(l=0,r=0,t=40,b=0), yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig_states, use_container_width=True)
    st.caption("📡 Source: CDC Open Data Portal")

st.markdown("---")
st.markdown("## 🔬 Country-Level Data Table")
if not country_df.empty:
    search = st.text_input("Filter by country:", "")
    display_df = country_df if not search else country_df[country_df["country"].str.lower().str.contains(search.lower())]
    st.dataframe(display_df[["country","cases","deaths","recovered","active","cases_per_million","population"]].sort_values("cases", ascending=False).reset_index(drop=True), use_container_width=True, height=350)

st.markdown("---")
st.markdown("<div style='text-align:center;color:#666;font-size:13px;'>MedFusion Hackfest 2026 · Mahindra University, Hyderabad · disease.sh · WHO GHO · ProMED · CDC</div>", unsafe_allow_html=True)
