
# PEPE P‑MAFI Dashboard

Streamlit‑based real‑time dashboard that computes and visualises the **PEPE Multi‑Factor Alpha Fusion Index (P‑MAFI)**.

## ⚙️  How it works
1. Pulls data every 5 minutes from:
   * **CryptoQuant** – Funding Rate / Open Interest
   * **IntoTheBlock** – Whale Large Transactions
   * **Coinalyze** – Order Book Imbalance
   * **Santiment** – Social Volume  

2. Normalises each variable to z‑score (7‑day look‑back).

3. Calculates:
```
P‑MAFI = 0.28·Funding_z + 0.22·Whale_z + 0.18·Social_z + 0.15·OBI_z
```

4. Displays charts + current LONG/SHORT/NEUTRAL signal.

## 🛠  Run locally
```bash
git clone https://github.com/yourname/pmafi_dashboard.git
cd pmafi_dashboard
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export CRYPTOQUANT_KEY=YOUR_KEY
export INTOBLOCK_KEY=YOUR_KEY
export COINALYZE_KEY=YOUR_KEY
streamlit run app.py
```

## 🚀 Deploy free on Streamlit Cloud
1. Push this folder to GitHub  
2. Go to **https://share.streamlit.io** → **"New app"**  
3. Set repository + branch, point main file to `app.py`  
4. Add **Secrets** with your API keys:
```
CRYPTOQUANT_KEY="..."
INTOBLOCK_KEY="..."
COINALYZE_KEY="..."
```

## ⚠️  Disclaimers
* All API endpoints subject to provider rate‑limits / paid tiers  
* Trading signals are experimental research, **not** financial advice.
