import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings('ignore')


# ─── PAGE CONFIG ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Nigeria Incidents Dashboard",
    page_icon="🇳🇬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── CUSTOM CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {font-size:2.2rem; font-weight:800; color:#1a1a2e; margin-bottom:0.2rem;}
    .sub-header  {font-size:1rem;   color:#555;       margin-bottom:1.5rem;}
    .metric-card {background:#f7f9fc; border-radius:10px; padding:1rem 1.5rem;
                  border-left:5px solid #e63946; text-align:center;}
    .metric-num  {font-size:2rem; font-weight:700; color:#e63946;}
    .metric-lab  {font-size:0.85rem; color:#666; margin-top:0.2rem;}
    hr {border:none; border-top:1px solid #eee; margin:1.5rem 0;}
</style>
""", unsafe_allow_html=True)

# ─── DATA LOADING ─────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_csv("incidents.csv")
    df['Start date'] = df['Start date'].replace('2023-00-20', '2023-01-20')
    df['Start date'] = pd.to_datetime(df['Start date'], errors='coerce')
    df['End date']   = pd.to_datetime(df['End date'],   errors='coerce')
    df.dropna(subset=['Start date'], inplace=True)

    df['State']      = df['Title'].apply(lambda x: x.split(',')[-1].strip())
    df['Year']       = df['Start date'].dt.year
    df['Month']      = df['Start date'].dt.month
    df['Month_Name'] = df['Start date'].dt.strftime('%b')
    df['Quarter']    = df['Start date'].dt.quarter

    def categorize(title):
        t = title.lower()
        if any(k in t for k in ['gunmen','bandits','armed','herdsmen','attack','robbers','gunshot']):
            return 'Armed Attack/Banditry'
        elif any(k in t for k in ['auto crash','accident','crash','road','vehicle','truck','bus']):
            return 'Road Accident'
        elif any(k in t for k in ['boko haram','iswap','terrorist','insurgent','bomber']):
            return 'Terrorism/Insurgency'
        elif any(k in t for k in ['flood','storm','rain','lightning','lightening','windstorm','erosion','landslide','heat wave']):
            return 'Natural Disaster'
        elif any(k in t for k in ['fire','explosion','gas','tanker fire','inferno','burnt']):
            return 'Fire/Explosion'
        elif any(k in t for k in ['food poison','cholera','disease','illness','poison','snake']):
            return 'Disease/Poisoning'
        elif 'stampede' in t:
            return 'Stampede'
        elif any(k in t for k in ['cult','gang clash','communal','clash']):
            return 'Communal/Cult Clash'
        elif any(k in t for k in ['kidnap','abduct']):
            return 'Kidnapping'
        elif any(k in t for k in ['extrajudicial','police kill','military','security forces','soldiers','army']):
            return 'Security Forces Incident'
        elif any(k in t for k in ['drown','boat','canoe','fishing','capsize','river','sea']):
            return 'Drowning/Water Accident'
        else:
            return 'Other Violence/Incident'

    df['Category'] = df['Title'].apply(categorize)
    return df

df = load_data()

# ─── SIDEBAR FILTERS ──────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/commons/thumb/7/79/Flag_of_Nigeria.svg/320px-Flag_of_Nigeria.svg.png", width=120)
    st.markdown("## 🔍 Filters")

    years = sorted(df['Year'].dropna().unique().astype(int))
    selected_years = st.multiselect("Year", years, default=years)

    all_cats = sorted(df['Category'].unique())
    selected_cats = st.multiselect("Incident Category", all_cats, default=all_cats)

    all_states = sorted(df['State'].unique())
    selected_states = st.multiselect("State", all_states, default=all_states)

    st.markdown("---")
    st.caption("Data: Kaggle — Incidents, Accidents and Violence in Nigeria")

# ─── APPLY FILTERS ────────────────────────────────────────────────────────────
filtered = df[
    df['Year'].isin(selected_years) &
    df['Category'].isin(selected_cats) &
    df['State'].isin(selected_states)
]

# ─── HEADER ───────────────────────────────────────────────────────────────────
st.markdown('<div class="main-header">🇳🇬 Nigeria Incidents, Accidents & Violence Dashboard</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Interactive analysis of security incidents, fatalities, and trends across Nigeria (2022–2025)</div>', unsafe_allow_html=True)

# ─── KPI CARDS ────────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5 = st.columns(5)
metrics = [
    (k1, f"{len(filtered):,}", "Total Incidents"),
    (k2, f"{filtered['Number of deaths'].sum():,}", "Total Fatalities"),
    (k3, f"{filtered['State'].nunique()}", "States Affected"),
    (k4, f"{filtered['Number of deaths'].mean():.1f}", "Avg Deaths/Incident"),
    (k5, f"{filtered['Number of deaths'].max()}", "Highest Single Event"),
]
for col, num, label in metrics:
    with col:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-num">{num}</div>
            <div class="metric-lab">{label}</div>
        </div>""", unsafe_allow_html=True)

st.markdown("<hr>", unsafe_allow_html=True)

# ─── ROW 1: YEARLY TREND + CATEGORY PIE ───────────────────────────────────────
col1, col2 = st.columns([3, 2])

with col1:
    st.subheader("📈 Incidents & Fatalities by Year")
    yearly = filtered.groupby('Year').agg(
        Incidents=('Identifier','count'),
        Deaths=('Number of deaths','sum')
    ).reset_index()

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=yearly['Year'], y=yearly['Incidents'],
                         name='Incidents', marker_color='#457b9d', opacity=0.8), secondary_y=False)
    fig.add_trace(go.Scatter(x=yearly['Year'], y=yearly['Deaths'],
                             name='Deaths', mode='lines+markers',
                             line=dict(color='#e63946', width=3),
                             marker=dict(size=8)), secondary_y=True)
    fig.update_layout(height=360, margin=dict(l=10,r=10,t=10,b=10), legend=dict(orientation='h'))
    fig.update_yaxes(title_text="Incidents", secondary_y=False)
    fig.update_yaxes(title_text="Deaths", secondary_y=True)
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("🥧 Incidents by Category")
    cat_counts = filtered['Category'].value_counts().reset_index()
    cat_counts.columns = ['Category', 'Count']
    fig2 = px.pie(cat_counts, names='Category', values='Count',
                  color_discrete_sequence=px.colors.qualitative.Set3,
                  hole=0.35)
    fig2.update_layout(height=360, margin=dict(l=10,r=10,t=10,b=10),
                       legend=dict(font=dict(size=10)))
    fig2.update_traces(textposition='inside', textinfo='percent')
    st.plotly_chart(fig2, use_container_width=True)

# ─── ROW 2: TOP STATES ────────────────────────────────────────────────────────
col3, col4 = st.columns(2)

with col3:
    st.subheader("🗺️ Top States by Incident Count")
    top_states_inc = filtered['State'].value_counts().head(15).reset_index()
    top_states_inc.columns = ['State', 'Incidents']
    fig3 = px.bar(top_states_inc.sort_values('Incidents'), x='Incidents', y='State',
                  orientation='h', color='Incidents',
                  color_continuous_scale='Blues', text='Incidents')
    fig3.update_traces(textposition='outside')
    fig3.update_layout(height=430, margin=dict(l=10,r=10,t=10,b=10),
                       coloraxis_showscale=False)
    st.plotly_chart(fig3, use_container_width=True)

with col4:
    st.subheader("💀 Top States by Total Fatalities")
    top_states_d = filtered.groupby('State')['Number of deaths'].sum().sort_values(ascending=False).head(15).reset_index()
    top_states_d.columns = ['State', 'Deaths']
    fig4 = px.bar(top_states_d.sort_values('Deaths'), x='Deaths', y='State',
                  orientation='h', color='Deaths',
                  color_continuous_scale='Reds', text='Deaths')
    fig4.update_traces(textposition='outside')
    fig4.update_layout(height=430, margin=dict(l=10,r=10,t=10,b=10),
                       coloraxis_showscale=False)
    st.plotly_chart(fig4, use_container_width=True)

# ─── ROW 3: MONTHLY PATTERN + LETHALITY ───────────────────────────────────────
col5, col6 = st.columns(2)

with col5:
    st.subheader("📅 Monthly Fatality Pattern")
    month_order = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
    monthly = filtered.groupby('Month_Name')['Number of deaths'].sum().reindex(month_order).reset_index()
    monthly.columns = ['Month', 'Deaths']
    fig5 = px.bar(monthly, x='Month', y='Deaths', color='Deaths',
                  color_continuous_scale='OrRd', text='Deaths')
    fig5.update_traces(textposition='outside')
    fig5.update_layout(height=360, margin=dict(l=10,r=10,t=10,b=10),
                       coloraxis_showscale=False)
    st.plotly_chart(fig5, use_container_width=True)

with col6:
    st.subheader("⚠️ Lethality Index by Category")
    lethality = filtered.groupby('Category')['Number of deaths'].mean().sort_values(ascending=True).reset_index()
    lethality.columns = ['Category', 'Avg Deaths']
    lethality['Avg Deaths'] = lethality['Avg Deaths'].round(1)
    fig6 = px.bar(lethality, x='Avg Deaths', y='Category', orientation='h',
                  color='Avg Deaths', color_continuous_scale='YlOrRd', text='Avg Deaths')
    fig6.update_traces(textposition='outside')
    fig6.update_layout(height=360, margin=dict(l=10,r=10,t=10,b=10),
                       coloraxis_showscale=False)
    st.plotly_chart(fig6, use_container_width=True)

# ─── ROW 4: HEATMAP + TOP 10 DEADLIEST ────────────────────────────────────────
col7, col8 = st.columns([3, 2])

with col7:
    st.subheader("🔥 Incident Heatmap: Top States × Year")
    top12 = filtered['State'].value_counts().head(12).index
    pivot = filtered[filtered['State'].isin(top12)].pivot_table(
        index='State', columns='Year', values='Identifier', aggfunc='count', fill_value=0
    )
    fig7 = px.imshow(pivot, color_continuous_scale='YlOrRd',
                     text_auto=True, aspect='auto')
    fig7.update_layout(height=400, margin=dict(l=10,r=10,t=10,b=10))
    st.plotly_chart(fig7, use_container_width=True)

with col8:
    st.subheader("🏴‍☠️ Top 10 Deadliest Incidents")
    top10 = filtered.nlargest(10, 'Number of deaths')[['Title','Start date','Number of deaths']].copy()
    top10['Start date'] = top10['Start date'].dt.strftime('%b %Y')
    top10.columns = ['Incident', 'Date', 'Deaths']
    top10 = top10.reset_index(drop=True)
    top10.index = top10.index + 1
    st.dataframe(top10, use_container_width=True, height=360)

# ─── FOOTER ───────────────────────────────────────────────────────────────────
st.markdown("<hr>", unsafe_allow_html=True)
st.markdown("""
<div style='text-align:center; color:#888; font-size:0.85rem;'>
    Data Source: <a href='https://www.kaggle.com/datasets/jogwums/incidents-accidents-and-violence-in-nigeria' target='_blank'>Kaggle — Incidents, Accidents and Violence in Nigeria</a> &nbsp;|&nbsp;
    Built with Streamlit & Plotly
</div>
""", unsafe_allow_html=True)
