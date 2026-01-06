import sys
from pathlib import Path

# Ajouter le répertoire parent au path
sys.path.append(str(Path(__file__).parent.parent))

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime
from utils.data_loader import load_multi_asset
from utils.strategies import buy_and_hold
from utils.metrics import compute_metrics

# =====================
# CONFIGURATION PAGE
# =====================
st.set_page_config(
    page_title="Quant B - Multi-Asset Portfolio",
    page_icon="💼",
    layout="wide"
)

st.title("📊 Quant B — Multi-Asset Portfolio")
st.markdown("***Analyse comparative Buy & Hold multi-actifs***")

# =====================
# SIDEBAR PARAMS
# =====================
st.sidebar.header("⚙️ Paramètres du portefeuille")

symbols = st.sidebar.multiselect(
    "Sélectionnez les actifs",
    ["BTC-USD", "ETH-USD", "ENGI.PA", "AAPL", "MSFT", "GOOG", "TSLA"],
    default=["BTC-USD", "ETH-USD", "AAPL"]
)

period = st.sidebar.selectbox(
    "Période",
    ["1mo", "3mo", "6mo", "1y", "2y"],
    index=3
)

initial_capital = st.sidebar.number_input(
    "Capital initial ($)",
    value=10000,
    min_value=1000,
    step=1000
)

st.sidebar.markdown("### Allocation des actifs")
weights = []
for s in symbols:
    w = st.sidebar.slider(f"Poids {s} (%)", 0, 100, 100 // len(symbols))
    weights.append(w / 100)

# Normaliser les poids pour que la somme = 1
weights = np.array(weights)
weights = weights / weights.sum()

# =====================
# CHARGEMENT DES DONNÉES
# =====================
data = load_multi_asset(symbols, period)
if data.empty:
    st.error("Données non disponibles pour les actifs sélectionnés")
    st.stop()

# =====================
# BUY & HOLD POUR CHAQUE ACTIF
# =====================
st.subheader("Buy & Hold - Actifs Individuels")

bh_results = {}
for i, s in enumerate(symbols):
    # Créer un DataFrame avec une colonne 'Close'
    asset_data = pd.DataFrame({'Close': data[s]})
    bh_results[s] = buy_and_hold(asset_data, initial_capital * weights[i])
    
    st.write(f"**{s}**")
    st.metric(
        label="Valeur finale",
        value=f"${bh_results[s]['final_value']:.0f}",
        delta=f"{bh_results[s]['profit_pct']:.2f} %"
    )

# =====================
# PORTEFEUILLE PONDÉRÉ
# =====================
portfolio_values = sum(bh_results[s]["portfolio_values"] for s in symbols)
portfolio_final_value = portfolio_values[-1]
portfolio_profit_pct = (portfolio_final_value - initial_capital) / initial_capital * 100

st.subheader("🏦 Buy & Hold - Portefeuille Pondéré")
st.metric(
    label="Valeur finale du portefeuille",
    value=f"${portfolio_final_value:,.0f}",
    delta=f"{portfolio_profit_pct:.2f} %"
)

# =====================
# VISUALISATION
# =====================
fig = go.Figure()
# Tracer chaque actif
for s in symbols:
    fig.add_trace(go.Scatter(
        x=data.index,
        y=data[s],
        name=s
    ))
# Tracer valeur cumulative portefeuille
fig.add_trace(go.Scatter(
    x=data.index,
    y=portfolio_values,
    name="Portefeuille pondéré",
    line=dict(color="black", width=3)
))
fig.update_layout(
    title="Prix des actifs & valeur cumulative du portefeuille",
    height=600
)
st.plotly_chart(fig, use_container_width=True)

# =====================
# MATRICE DE CORRÉLATION & DIVERSIFICATION
# =====================
st.subheader("📈 Analyse de portefeuille")

corr_matrix = data.pct_change().corr()
st.markdown("**Matrice de corrélation**")
st.dataframe(corr_matrix)

st.markdown(f"**Volatilité annualisée du portefeuille :** {np.std(np.diff(portfolio_values)/portfolio_values[:-1])*np.sqrt(252)*100:.2f} %")
st.markdown(f"**Rendement total :** {((portfolio_final_value/initial_capital)-1)*100:.2f} %")

# =====================
# COMPARAISON VISUELLE
# =====================
st.subheader("📊 Comparaison normalisée")
compare_df = pd.DataFrame({'Date': data.index})
for s in symbols:
    compare_df[s] = data[s] / data[s].iloc[0]
compare_df["Portefeuille"] = portfolio_values / portfolio_values[0]

fig_compare = go.Figure()
for col in compare_df.columns[1:]:
    fig_compare.add_trace(go.Scatter(x=compare_df['Date'], y=compare_df[col], name=col))
st.plotly_chart(fig_compare, use_container_width=True)

# =====================
# MÉTRIQUES
# =====================
portfolio_metrics = compute_metrics(portfolio_values)
st.subheader("📊 Métriques du portefeuille")
for k, v in portfolio_metrics.items():
    st.write(f"**{k} :** {v}")

# =====================
# CONCLUSION
# =====================
st.subheader("🎯 Conclusion")
st.info(f"""
- Capital initial : ${initial_capital:,.0f}
- Portefeuille final : ${portfolio_final_value:,.0f} ({portfolio_profit_pct:.2f} %)
- La diversification réduit le risque comparé aux actifs individuels.
""")

st.caption(f"Analyse réalisée le {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
