
import os
import time
import requests
import pandas as pd
import numpy as np
import streamlit as st

# ------------------ CONFIG ------------------
CRYPTOQUANT_KEY = os.getenv("CRYPTOQUANT_KEY", "")
INTOBLOCK_KEY   = os.getenv("INTOBLOCK_KEY", "")
COINALYZE_KEY   = os.getenv("COINALYZE_KEY", "")
LOOKBACK_DAYS   = int(os.getenv("LOOKBACK_DAYS", "7"))
SYMBOL          = "PEPE"

st.set_page_config(page_title="PEPE P‑MAFI Dashboard", layout="wide")
st.title("📈 PEPE Multi‑Factor Alpha Fusion Index (P‑MAFI) Dashboard")

# autorefresh every 5 minutes
st_autorefresh = st.experimental_rerun
st_autorefresh_interval_sec = 300

# ------------------ API WRAPPERS ------------------
def fetch_cryptoquant_funding():
    """Returns DataFrame with ['timestamp','funding_rate']"""
    if not CRYPTOQUANT_KEY:
        return pd.DataFrame()
    url = f"https://api.cryptoquant.com/v1/derivatives/funding-rates?symbol={SYMBOL}USDT&interval=5m"
    headers = {"Authorization": f"Bearer {CRYPTOQUANT_KEY}"}
    r = requests.get(url, headers=headers, timeout=10)
    r.raise_for_status()
    data = r.json()['result']
    df = pd.DataFrame(data)
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    return df[['timestamp','funding_rate']]

def fetch_intoblock_whale():
    if not INTOBLOCK_KEY:
        return pd.DataFrame()
    url = f"https://api.intotheblock.com/v1/crypto/{SYMBOL.lower()}/large_txs?interval=5m"
    headers = {"Authorization": f"Bearer {INTOBLOCK_KEY}"}
    r = requests.get(url, headers=headers, timeout=10)
    r.raise_for_status()
    data = r.json()['data']
    df = pd.DataFrame(data)
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
    df.rename(columns={'net_inflow':'whale_inflow'}, inplace=True)
    return df[['timestamp','whale_inflow']]

def fetch_coinalyze_obi():
    if not COINALYZE_KEY:
        return pd.DataFrame()
    url = f"https://api.coinalyze.net/v1/orderbook/imbalance?symbol={SYMBOL.lower()}usdt&interval=5m&api_key={COINALYZE_KEY}"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    data = r.json()['data']
    df = pd.DataFrame(data, columns=['timestamp','obi'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
    return df

def fetch_social_sentiment():
    # Placeholder: Use Santiment's free API for social volume
    url = f"https://api2.santiment.net/graphql"
    query = '''
    {
        socialVolume(
            selector: {slug: "pepe"}
            from: "-{LOOKBACK}"
            to: "utc_now"
            interval: "5m") {
                datetime
                volume
            }
    }'''.replace("{LOOKBACK}", f"{LOOKBACK_DAYS}d")
    params = {"query": query}
    r = requests.post(url, json=params, timeout=10)
    if r.status_code!=200: return pd.DataFrame()
    j = r.json()
    data = j['data']['socialVolume']
    df = pd.DataFrame(data)
    df['timestamp'] = pd.to_datetime(df['datetime'])
    df.rename(columns={'volume':'social_volume'}, inplace=True)
    return df[['timestamp','social_volume']]

# ------------------ DATA MERGE ------------------
@st.cache_data(ttl=300)
def get_merged_data():
    df_fund = fetch_cryptoquant_funding()
    df_whale = fetch_intoblock_whale()
    df_obi   = fetch_coinalyze_obi()
    df_soc   = fetch_social_sentiment()

    dfs = [df_fund, df_whale, df_obi, df_soc]
    base = pd.DataFrame({'timestamp': pd.date_range(end=pd.Timestamp.utcnow(), periods=LOOKBACK_DAYS*288, freq='5min')})
    for d in dfs:
        if d.empty: continue
        base = base.merge(d, on='timestamp', how='left')
    base.fillna(method='ffill', inplace=True)
    base.fillna(0, inplace=True)
    return base

def compute_z(df, col):
    return (df[col] - df[col].rolling(LOOKBACK_DAYS*288).mean()) / df[col].rolling(LOOKBACK_DAYS*288).std()

# ------------------ MAIN ------------------
df = get_merged_data()
if df.empty:
    st.warning("No data available. Check API keys.")
    st.stop()

df['funding_z'] = compute_z(df, 'funding_rate')
df['whale_z'] = compute_z(df, 'whale_inflow')
df['social_z'] = compute_z(df, 'social_volume')
df['obi_z'] = compute_z(df, 'obi')

df['pmafi'] = 0.28*df['funding_z'] + 0.22*df['whale_z'] + 0.18*df['social_z'] + 0.15*df['obi_z']

# ------------------ DISPLAY ------------------
latest = df.iloc[-1]
col1, col2 = st.columns([2,1])
with col1:
    st.metric("P‑MAFI (latest)", f"{latest['pmafi']:.2f}", delta=None)
    st.line_chart(df.set_index('timestamp')['pmafi'][-288:])
with col2:
    st.write("### Component Z‑Scores")
    st.write(f"**Funding Rate:** {latest['funding_z']:.2f}")
    st.write(f"**Whale Flow:** {latest['whale_z']:.2f}")
    st.write(f"**Social Volume:** {latest['social_z']:.2f}")
    st.write(f"**Orderbook Imbalance:** {latest['obi_z']:.2f}")

# ------------------ TRADING SIGNAL ------------------
signal = "NEUTRAL"
if latest['pmafi'] >= 1 and latest['funding_z'] < 2 and latest['whale_z']>0:
    signal = "LONG"
elif latest['pmafi'] <= -1 and latest['funding_z'] > -2 and latest['whale_z']<0:
    signal = "SHORT"

st.subheader(f"🚦 Current Signal: **{signal}**")
st.caption("Trading signals are experimental and not financial advice.")

