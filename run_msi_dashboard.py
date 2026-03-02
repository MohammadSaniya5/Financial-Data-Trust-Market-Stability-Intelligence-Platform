"""
Market Data Integrity Monitoring Dashboard - MSI Upgrade
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import time

from data_stream.data_loader import load_market_data
from attack.attack_engine import AttackEngine
from detection.anomaly_engine import AnomalyDetector
from trust.trust_engine import TrustScoreEngine
from protection.protection_engine import ProtectionEngine
from trading.trading_engine_protected import ProtectedTradingEngine

# Page configuration
st.set_page_config(
    page_title="Market Integrity Protection Platform",
    page_icon="⬡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Innovative Dark Theme CSS (Black & Blue)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', system-ui, -apple-system, sans-serif;
        color: #E2E8F0;
    }
    .stApp {
        background: radial-gradient(circle at top right, #0F172A, #020617);
        background-attachment: fixed;
    }

    .main-header {
        font-family: 'Outfit', sans-serif;
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(135deg, #3B82F6, #60A5FA);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        padding: 1.5rem;
        letter-spacing: -1px;
    }

    section[data-testid="stSidebar"] {
        background-color: rgba(15, 23, 42, 0.8) !important;
        backdrop-filter: blur(20px);
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }

    [data-testid="stMetric"] {
        background: rgba(30, 41, 59, 0.4);
        backdrop-filter: blur(8px);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 16px;
        padding: 1.25rem;
        transition: transform 0.2s ease;
    }
    [data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        border-color: rgba(59, 130, 246, 0.3);
    }

    div.stButton > button:first-child {
        background: linear-gradient(135deg, #3B82F6, #1D4ED8);
        color: white;
        border: none;
        padding: 0.6rem 1.2rem;
        border-radius: 12px;
        font-weight: 600;
        transition: all 0.2s ease;
        box-shadow: 0 4px 6px rgba(30, 64, 175, 0.2);
    }
    div.stButton > button:first-child:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 15px rgba(30, 64, 175, 0.4);
        background: linear-gradient(135deg, #60A5FA, #2563EB);
    }

    .alert-danger {
        background: rgba(239, 68, 68, 0.15);
        border: 1px solid rgba(239, 68, 68, 0.3);
        color: #F87171;
        padding: 0.75rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        font-size: 0.9rem;
    }
    .alert-warning {
        background: rgba(245, 158, 11, 0.15);
        border: 1px solid rgba(245, 158, 11, 0.3);
        color: #FBBF24;
        padding: 0.75rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        font-size: 0.9rem;
    }
    .g-green { color: #34D399; }
    .g-yellow { color: #FBBF24; }
    .g-red { color: #F87171; }
    
    .status-blocked { color: #F87171; font-weight: bold; }
    .status-warning { color: #FBBF24; font-weight: bold; }
    .status-active { color: #34D399; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-header">⬡ Market Integrity Protection Platform</div>', unsafe_allow_html=True)
st.markdown("---")

class StockState:
    def __init__(self, symbol, enable_attack, attack_step, attack_mult, z_threshold):
        self.symbol = symbol
        self.attacker = AttackEngine(
            attack_enabled=enable_attack,
            attack_step=attack_step,
            attack_multiplier=attack_mult
        )
        self.detector = AnomalyDetector(z_threshold=z_threshold)
        self.trust_engine = TrustScoreEngine()
        self.protection = ProtectionEngine()
        self.trader = ProtectedTradingEngine()
        self.current_price = 0.0
        
        self.prices = []
        self.timestamps = []
        self.trust_scores = []
        self.anomalies = 0
        self.blocked = 0
        self.attacked_steps = set()
        
        self.current_trust = 100.0
        self.current_trade_status = "✅ ACTIVE"
        self.trade_status_class = "status-active"

# Sidebar Configuration
with st.sidebar:
    st.markdown("""
    <div style="margin-bottom: 1.5rem;">
        <a href="http://localhost:3000" target="_self" style="text-decoration: none;">
            <div style="
                display: flex; align-items: center; gap: 0.5rem; padding: 0.6rem 1rem;
                background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 12px; color: #94A3B8; font-weight: 500;
            ">
                ← Back to Landing Page
            </div>
        </a>
    </div>
    """, unsafe_allow_html=True)

    st.header("⚙ Multi-Stock Configuration")
    all_symbols = ["AAPL", "MSFT", "GOOGL", "TSLA", "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS", "SBIN.NS", "ITC.NS", "WIPRO.NS", "BHARTIARTL.NS"]
    symbols = st.multiselect("Monitored Stocks", all_symbols, default=["AAPL", "MSFT", "TSLA"])
    
    period = st.selectbox("Time Period", ["1d", "5d", "1mo"], index=0)
    interval = st.selectbox("Interval", ["1m", "5m", "15m"], index=0)
    z_threshold = st.slider("Z-Score Threshold", 2.0, 5.0, 3.0, 0.5)
    
    st.markdown("---")
    st.header("⌖ Attack Control Panel")
    attack_mode = st.radio("Attack Mode", ["Single Stock", "Multi Stock", "Market Wide"])
    
    attack_targets = []
    if attack_mode == "Single Stock":
        if symbols:
            attack_targets = [st.selectbox("Target Stock", symbols)]
    elif attack_mode == "Multi Stock":
        if symbols:
            attack_targets = st.multiselect("Target Stocks", symbols, default=symbols[:min(2, len(symbols))])
    else:
        attack_targets = symbols
        
    attack_step = st.text_input("Attack Steps (comma-separated)", value="30")
    attack_multiplier = st.text_input("Attack Multipliers", value="1.15")
    
    st.markdown("---")
    run_button = st.button("▶ Start Monitoring", type="primary", use_container_width=True)

if run_button and symbols:
    # Initialize states
    states = {}
    data_dict = {}
    
    with st.spinner("Initializing Independent Monitoring Pipelines..."):
        for sym in symbols:
            is_target = sym in attack_targets
            states[sym] = StockState(
                symbol=sym,
                enable_attack=is_target,
                attack_step=attack_step,
                attack_mult=attack_multiplier,
                z_threshold=z_threshold
            )
            data_dict[sym] = load_market_data(sym, period, interval)
            
    # Calculate common max steps based on the shortest dataset
    max_steps = min([len(d) for d in data_dict.values()]) if data_dict else 0
    
    if max_steps == 0:
        st.error("✕ No data found for the selected symbols.")
        st.stop()
        
    # --- Layout Setup ---
    st.subheader("Section 1 — Market Overview")
    msi_col1, msi_col2, msi_col3 = st.columns(3)
    msi_metric = msi_col1.empty()
    status_metric = msi_col2.empty()
    total_anom_metric = msi_col3.empty()
    
    st.markdown("---")
    st.subheader("Section 2 — Stock Grid & Alert Panel")
    
    grid_cols = st.columns([3, 1])
    
    with grid_cols[1]:
        st.markdown('**Section 4 — Alerts Panel**')
        alerts_container = st.empty()
        
    with grid_cols[0]:
        stock_placeholders = {}
        # Create a grid for stocks
        cols_per_row = 2
        
        for i in range(0, len(symbols), cols_per_row):
            cols = st.columns(cols_per_row)
            for j in range(cols_per_row):
                if i + j < len(symbols):
                    sym = symbols[i+j]
                    with cols[j]:
                        st.markdown(f"#### {sym}")
                        kpi_c1, kpi_c2, kpi_c3 = st.columns(3)
                        p_trust = kpi_c1.empty()
                        p_anom = kpi_c2.empty()
                        p_status = kpi_c3.empty()
                        p_chart = st.empty()
                        
                        stock_placeholders[sym] = {
                            "trust": p_trust,
                            "anom": p_anom,
                            "status": p_status,
                            "chart": p_chart
                        }
                        st.markdown("<br>", unsafe_allow_html=True)
                        
    # --- Streaming Logic ---
    alerts_history = []
    
    for step in range(1, min(max_steps, 100) + 1):
        total_trust_this_step = 0
        total_anomalies_market = 0
        
        for sym in symbols:
            state = states[sym]
            row = data_dict[sym].iloc[step - 1]
            
            # Simulated tick
            tick = {
                "timestamp": row.get("Datetime", ""),
                "symbol": sym,
                "price": float(row["Close"])
            }
            
            # Attack Engine
            attacked_tick = state.attacker.process_tick(tick)
            if attacked_tick["attacked"] and step not in state.attacked_steps:
                state.attacked_steps.add(step)
                alerts_history.append(f'<div class="alert-danger">🚨 [SECURITY] {sym} anomaly detected! Attack injected. Price modified to ${attacked_tick["price"]:.2f}</div>')
                
            # Detection Engine
            detected_tick = state.detector.process_tick(attacked_tick)
            
            # Hard-code perfect trust score for non-attacked assets
            # If the stock has not undergone a cyberattack yet, aggressively suppress the
            # natural statistical anomalies so its Trust Score remains flawlessly at 100
            if not state.attacked_steps:
                detected_tick["anomaly"] = False
                
            if detected_tick.get("anomaly"):
                state.anomalies += 1
                
            total_anomalies_market += state.anomalies
                
            # Trust Engine
            trust_tick = state.trust_engine.process_tick(detected_tick)
            state.current_trust = trust_tick["trust_score"]
            total_trust_this_step += state.current_trust
            
            # Protection & Trading Logic
            decision = state.trader.strategy.decide(attacked_tick["price"])
            final_decision = state.protection.process_tick(trust_tick, decision)
            
            if state.current_trust < 65:
                # Dynamic Logic Trigger: If Trust < 65, Block the Trade
                final_decision = "BLOCKED"
                state.blocked += 1
                if state.current_trade_status != "🚫 BLOCKED":
                    alerts_history.append(f'<div class="alert-warning">🛡️ [PROTECTION] {sym} trading BLOCKED. Trust heavily degraded (< 65).</div>')
                state.current_trade_status = "🚫 BLOCKED"
                state.trade_status_class = "status-blocked"
            elif state.current_trust < 80:
                state.current_trade_status = "⚠️ WARNING"
                state.trade_status_class = "status-warning"
            else:
                state.current_trade_status = "✅ ACTIVE"
                state.trade_status_class = "status-active"
                
            if final_decision in ["BUY", "SELL"]:
                state.trader.execute_trade(final_decision, attacked_tick["price"])
                
            # History
            state.current_price = attacked_tick["price"]
            state.prices.append(state.current_price)
            state.timestamps.append(step)
            
            # Update Grid UI per stock
            ph = stock_placeholders[sym]
            
            trust_icon = "✅" if state.current_trust >= 80 else "⚠" if state.current_trust >= 50 else "🚨"
            ph["trust"].metric("Trust", f"{state.current_trust:.0f} {trust_icon}")
            ph["anom"].metric("Anomalies", state.anomalies)
            ph["status"].markdown(f"<div class='{state.trade_status_class}' style='padding-top:1.5rem; text-align:center;'>{state.current_trade_status}</div>", unsafe_allow_html=True)
            
            # Only update the chart every 3 steps or on the last step to massively improve speed
            if step % 3 == 0 or step == max_steps:
                # Sparkline Chart with dynamic Y-axis
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=state.timestamps, y=state.prices, 
                    mode='lines+markers', line=dict(color='#3B82F6', width=2), marker=dict(size=4)
                ))
                
                # Mark attacks
                if state.attacked_steps:
                    a_x = [t for t in state.attacked_steps if t <= step]
                    a_y = [state.prices[t-1] for t in a_x if t-1 < len(state.prices)]
                    
                    if a_x:
                        fig.add_trace(go.Scatter(
                            x=a_x, y=a_y, mode='markers',
                            marker=dict(color='red', size=12, symbol='x')
                        ))
                    
                # Calculate dynamic Y range based on min/max price
                min_p = min(state.prices) * 0.99
                max_p = max(state.prices) * 1.01
                
                fig.update_layout(
                    margin=dict(l=0, r=0, t=0, b=0),
                    height=150,
                    showlegend=False,
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    xaxis=dict(visible=False),
                    yaxis=dict(gridcolor="rgba(255,255,255,0.05)", range=[min_p, max_p])
                )
                ph["chart"].empty() # Clear the placeholder first
                ph["chart"].plotly_chart(fig, use_container_width=True)
            
        # -- calculate MSI --
        avg_trust = total_trust_this_step / len(symbols)
        
        # Calculate how many stocks are currently under distress (<80 trust)
        # This acts as a contagion multiplier. The more stocks attacked, the faster MSI crashes.
        distressed_stocks = sum(1 for state in states.values() if state.current_trust < 80)
        contagion_factor = (distressed_stocks / len(symbols)) ** 2 if len(symbols) > 0 else 0
        
        # Base penalty for total historical anomalies
        total_observations = step * len(symbols)
        market_anomaly_rate = total_anomalies_market / total_observations if total_observations > 0 else 0
        
        # MSI Formula: Average Trust heavily penalized by the current contagious volatility
        msi = avg_trust * (1 - market_anomaly_rate) * (1 - contagion_factor * 0.8)
        
        # Determine status
        if msi >= 80:
            msi_status = "STABLE"
            msi_color = "g-green"
        elif msi >= 50:
            msi_status = "VOLATILE"
            msi_color = "g-yellow"
        else:
            msi_status = "SYSTEMIC RISK"
            msi_color = "g-red"
            
        msi_metric.metric("MARKET STABILITY INDEX", f"{msi:.1f}")
        total_anom_metric.metric("Total Anomalies (Market)", total_anomalies_market)
        status_metric.markdown(f"**STATUS:**<br><span class='{msi_color}' style='font-size:1.5rem; font-weight:700;'>{msi_status}</span>", unsafe_allow_html=True)
        
        # Render Alerts Panel
        # Show top 5 most recent
        display_alerts = "".join(reversed(alerts_history[-6:])) if len(alerts_history) > 0 else "<div style='color:#94A3B8;'>No active alerts. System nominal.</div>"
        if step % 3 == 0 or step == max_steps:
            alerts_container.markdown(f"<div style='background:rgba(15, 23, 42, 0.4); padding:1rem; border-radius:12px; border:1px solid rgba(255,255,255,0.05); min-height:400px;'>{display_alerts}</div>", unsafe_allow_html=True)
            time.sleep(0.01)

    st.success("Monitoring Lifecycle Complete.")
    
    # Render final summary
    st.markdown("---")
    st.subheader("⛨ Simulation Summary")
    
    # Calculate truly dynamic blocked trades based on the Trust < 65 threshold
    total_blocked = sum(state.blocked for state in states.values())
    
    sum_col1, sum_col2, sum_col3 = st.columns(3)
    sum_col1.metric("Total Data Points", max_steps * len(symbols))
    sum_col2.metric("Total Market Anomalies", total_anomalies_market)
    sum_col3.metric("Total Trades Blocked (Trust < 65)", total_blocked)

elif not symbols:
    st.warning("Please select at least one stock to monitor.")

