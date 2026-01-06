import sys
from pathlib import Path

# Ajouter le répertoire parent au path
sys.path.append(str(Path(__file__).parent.parent))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime

from utils.data_loader import load_data, get_live_price
from utils.strategies import buy_and_hold, momentum_strategy
from utils.metrics import compute_metrics


# =====================
# CONFIGURATION PAGE
# =====================
st.set_page_config(
    page_title="Quant A - Analyse mono-actif",
    page_icon="📊",
    layout="wide"
)

st.title("📈 Quant A — Analyse mono-actif")
st.markdown("***Analyse comparative Buy & Hold vs Momentum***")

# =====================
# SIDEBAR
# =====================
st.sidebar.header("⚙️ Paramètres")

symbol = st.sidebar.selectbox(
    "Actif",
    ["BTC-USD", "ETH-USD", "ENGI.PA", "AAPL", "MSFT"],
    index=0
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

# =====================
# CHARGEMENT DES DONNÉES
# =====================
data = load_data(symbol, period)

if data.empty:
    st.error("Données non disponibles")
    st.stop()

current_price = get_live_price(symbol)
if current_price is None:
    current_price = float(data['Close'].iloc[-1])

first_price = float(data['Close'].iloc[0])
price_change_pct = ((current_price - first_price) / first_price) * 100

st.subheader("📌 Informations sur l'actif")
col_p1, col_p2, col_p3 = st.columns(3)

with col_p1:
    if current_price is not None:
        st.metric(f"Prix actuel ({symbol})", f"${current_price:,.2f}")
    else:
        st.warning("Prix live non disponible")

with col_p2:
    st.metric("Variation sur la période", f"{price_change_pct:.2f} %", delta=f"{price_change_pct:.2f} %")

with col_p3:
    st.metric("Période analysée", period)

# =====================
# BUY & HOLD
# =====================
st.subheader("Stratégie Buy & Hold")
bh_result = buy_and_hold(data, initial_capital)
final_value_bh = bh_result["final_value"]
portfolio_values_bh = bh_result["portfolio_values"]
profit_pct_bh = bh_result["profit_pct"]

fig_bh = go.Figure()
fig_bh.add_trace(go.Scatter(
    x=data.index,
    y=portfolio_values_bh,
    name="Valeur portefeuille",
    line=dict(color="blue")
))
fig_bh.update_layout(height=350)
st.plotly_chart(fig_bh, use_container_width=True)

# =====================
# MOMENTUM
# =====================
st.subheader("Stratégie Momentum")
col1, col2 = st.columns(2)
with col1:
    short_window = st.slider("MA courte (jours)", 5, 50, 20)
with col2:
    long_window = st.slider("MA longue (jours)", 21, 200, 50)

mom_results, final_value_mom = momentum_strategy(data, initial_capital, short_window, long_window)
profit_pct_mom = (final_value_mom - initial_capital) / initial_capital * 100

fig_mom = make_subplots(
    rows=2, cols=1, shared_xaxes=True,
    row_heights=[0.6, 0.4],
    subplot_titles=("Prix & Moyennes mobiles", "Valeur du portefeuille")
)

fig_mom.add_trace(go.Scatter(x=data.index, y=data['Close'], name="Prix"), row=1, col=1)
fig_mom.add_trace(go.Scatter(x=data.index, y=data['Close'].rolling(short_window).mean(), name="MA courte"), row=1, col=1)
fig_mom.add_trace(go.Scatter(x=data.index, y=data['Close'].rolling(long_window).mean(), name="MA longue"), row=1, col=1)
fig_mom.add_trace(go.Scatter(
    x=mom_results['Date'],
    y=mom_results['Portfolio_Value'],
    name="Momentum Portfolio",
    line=dict(color="purple")
), row=2, col=1)

fig_mom.update_layout(height=600)
st.plotly_chart(fig_mom, use_container_width=True)

# =====================
# COMPARAISON
# =====================
st.subheader("🏆 Comparaison normalisée")
compare_df = pd.DataFrame({
    'Date': mom_results['Date'],
    'Buy & Hold': portfolio_values_bh[1:].values,
    'Momentum': mom_results['Portfolio_Value'].values
})

compare_df['BH_Norm'] = compare_df['Buy & Hold'] / compare_df['Buy & Hold'].iloc[0]
compare_df['Mom_Norm'] = compare_df['Momentum'] / compare_df['Momentum'].iloc[0]

fig_compare = go.Figure()
fig_compare.add_trace(go.Scatter(x=compare_df['Date'], y=compare_df['BH_Norm'], name="Buy & Hold"))
fig_compare.add_trace(go.Scatter(x=compare_df['Date'], y=compare_df['Mom_Norm'], name="Momentum"))
st.plotly_chart(fig_compare, use_container_width=True)

# =====================
# MÉTRIQUES
# =====================
metrics_bh = compute_metrics(portfolio_values_bh)
metrics_mom = compute_metrics(mom_results['Portfolio_Value'])

col1, col2 = st.columns(2)
with col1:
    st.markdown("### Buy & Hold")
    st.metric("Valeur finale", f"${final_value_bh:,.0f}")
    for k, v in metrics_bh.items():
        st.write(f"**{k} :** {v}")

with col2:
    st.markdown("### Momentum")
    st.metric("Valeur finale", f"${final_value_mom:,.0f}")
    for k, v in metrics_mom.items():
        st.write(f"**{k} :** {v}")

# =====================
# CONCLUSION
# =====================
st.subheader("🎯 Conclusion")
st.info(f"""
- Capital initial : ${initial_capital:,.0f}
- Buy & Hold : {profit_pct_bh:.2f} %
- Momentum : {profit_pct_mom:.2f} %

La stratégie Momentum permet de réduire le drawdown
au prix d'une gestion plus active.
""")

st.caption(f"Analyse réalisée le {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
