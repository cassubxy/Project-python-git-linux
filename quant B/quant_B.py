import sys
from pathlib import Path

# Add parent directory to path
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

import time

REFRESH_INTERVAL = 300  # 5 minutes in seconds
# Initialize timer in session_state
if 'last_refresh' not in st.session_state:
    st.session_state.last_refresh = time.time()

st.set_page_config(
    page_title="Quant B - Multi-Asset Portfolio",
    page_icon="💼",
    layout="wide"
)

st.title("Quant B - Multi-Asset Portfolio")
st.markdown("Comparative Buy & Hold multi-asset analysis")

# Auto-refresh info & control
time_since_refresh = int(time.time() - st.session_state.last_refresh)
next_refresh = REFRESH_INTERVAL - time_since_refresh

col_info1, col_info2, col_info3 = st.columns([2, 2, 1])
with col_info1:
    st.markdown(f"Last update: {datetime.fromtimestamp(st.session_state.last_refresh).strftime('%H:%M:%S')}")
with col_info2:
    if next_refresh > 0:
        st.markdown(f"Next refresh in: {next_refresh}s")
    else:
        st.markdown("Refreshing...")
with col_info3:
    if st.button("Refresh now"):
        st.session_state.last_refresh = time.time()
        st.rerun()

# Auto-refresh every 5 minutes
if time.time() - st.session_state.last_refresh > REFRESH_INTERVAL:
    st.session_state.last_refresh = time.time()
    st.rerun()

# Sidebar parameters
st.sidebar.header("Portfolio Settings")

symbols = st.sidebar.multiselect(
    "Select assets",
    ["BTC-USD", "ETH-USD", "ENGI.PA", "AAPL", "MSFT", "GOOG", "TSLA"],
    default=["BTC-USD", "ETH-USD", "AAPL"]
)

period = st.sidebar.selectbox(
    "Period",
    ["1mo", "3mo", "6mo", "1y", "2y"],
    index=3
)

initial_capital = st.sidebar.number_input(
    "Initial capital ($)",
    value=10000,
    min_value=1000,
    step=1000
)

st.sidebar.markdown("### Asset Allocation")
weights = []
for s in symbols:
    w = st.sidebar.slider(f"Weight {s} (%)", 0, 100, 100 // len(symbols))
    weights.append(w / 100)

# Normalize weights to sum to 1
weights = np.array(weights)
weights = weights / weights.sum()

st.sidebar.markdown("---")
st.sidebar.markdown("### Rebalancing Strategy")

rebalance_freq = st.sidebar.selectbox(
    "Rebalancing frequency",
    ["None", "Monthly", "Quarterly", "Yearly"],
    index=0,
    help="Rebalance portfolio to target weights at specified intervals"
)

if rebalance_freq != "None":
    st.sidebar.info(f"Portfolio will be rebalanced {rebalance_freq.lower()}")

# Data loading
data = load_multi_asset(symbols, period)
if data.empty:
    st.error("Data not available for selected assets")
    st.stop()

# Buy & Hold for each asset
st.subheader("Buy & Hold - Individual Assets")

bh_results = {}
for i, s in enumerate(symbols):
    asset_data = pd.DataFrame({'Close': data[s]})
    bh_results[s] = buy_and_hold(asset_data, initial_capital * weights[i])
    
    st.write(f"**{s}**")
    st.metric(
        label="Final value",
        value=f"${bh_results[s]['final_value']:.0f}",
        delta=f"{bh_results[s]['profit_pct']:.2f}%"
    )

# Weighted portfolio
st.subheader("Buy & Hold - Weighted Portfolio")

if rebalance_freq == "None":
    # Simple buy & hold without rebalancing
    portfolio_values = sum(bh_results[s]["portfolio_values"] for s in symbols)
    strategy_label = "Buy & Hold (No rebalancing)"
else:
    # Import rebalanced_portfolio function (add at top of file)
    from utils.strategies import rebalanced_portfolio
    
    # Apply rebalancing strategy
    freq_map = {"Monthly": "monthly", "Quarterly": "quarterly", "Yearly": "yearly"}
    portfolio_values = rebalanced_portfolio(data, weights, initial_capital, freq_map[rebalance_freq])
    strategy_label = f"Buy & Hold with {rebalance_freq} rebalancing"

portfolio_final_value = portfolio_values.iloc[-1]
portfolio_profit_pct = (portfolio_final_value - initial_capital) / initial_capital * 100

st.markdown(f"**Strategy:** {strategy_label}")
st.metric(
    label="Portfolio final value",
    value=f"${portfolio_final_value:,.0f}",
    delta=f"{portfolio_profit_pct:.2f}%"
)
portfolio_final_value = portfolio_values.iloc[-1]
portfolio_profit_pct = (portfolio_final_value - initial_capital) / initial_capital * 100

# Visualization
fig = go.Figure()

for s in symbols:
    fig.add_trace(go.Scatter(
        x=data.index,
        y=data[s],
        name=s
    ))

fig.add_trace(go.Scatter(
    x=data.index,
    y=portfolio_values,
    name="Weighted Portfolio",
    line=dict(color="black", width=3)
))

fig.update_layout(
    title="Asset Prices & Cumulative Portfolio Value",
    xaxis_title="Date",
    yaxis_title="Price ($)",
    height=600
)
st.plotly_chart(fig, use_container_width=True)

# Correlation matrix & diversification
st.subheader("Portfolio Analysis")

corr_matrix = data.pct_change().corr()
st.markdown("**Correlation Matrix**")
st.dataframe(corr_matrix.style.background_gradient(cmap='coolwarm', axis=None))

portfolio_volatility = np.std(np.diff(portfolio_values)/portfolio_values[:-1])*np.sqrt(252)*100
total_return = ((portfolio_final_value/initial_capital)-1)*100

col1, col2 = st.columns(2)
with col1:
    st.metric("Annualized Volatility", f"{portfolio_volatility:.2f}%")
with col2:
    st.metric("Total Return", f"{total_return:.2f}%")

# Normalized comparison
st.subheader("Normalized Comparison")
compare_df = pd.DataFrame({'Date': data.index})
for s in symbols:
    compare_df[s] = data[s] / data[s].iloc[0]
compare_df["Portfolio"] = portfolio_values / portfolio_values.iloc[0]

fig_compare = go.Figure()
for col in compare_df.columns[1:]:
    line_width = 3 if col == "Portfolio" else 1
    fig_compare.add_trace(go.Scatter(
        x=compare_df['Date'], 
        y=compare_df[col], 
        name=col,
        line=dict(width=line_width)
    ))

fig_compare.update_layout(
    title="Normalized Performance Comparison (Base = 1)",
    xaxis_title="Date",
    yaxis_title="Normalized Value",
    height=500
)
st.plotly_chart(fig_compare, use_container_width=True)

# Portfolio metrics
portfolio_metrics = compute_metrics(portfolio_values)
st.subheader("Portfolio Metrics")

col1, col2, col3, col4 = st.columns(4)
metrics_list = list(portfolio_metrics.items())

with col1:
    st.metric(metrics_list[0][0], metrics_list[0][1])
with col2:
    st.metric(metrics_list[1][0], metrics_list[1][1])
with col3:
    st.metric(metrics_list[2][0], metrics_list[2][1])
with col4:
    st.metric(metrics_list[3][0], metrics_list[3][1])

# Conclusion
st.subheader("Conclusion")
st.info(f"""
Portfolio Summary:
- Initial capital: ${initial_capital:,.0f}
- Final portfolio value: ${portfolio_final_value:,.0f} ({portfolio_profit_pct:+.2f}%)
- Diversification reduces risk compared to individual assets
- Number of assets: {len(symbols)}
""")

st.caption(f"Analysis performed on {datetime.now().strftime('%Y-%m-%d at %H:%M:%S')}")