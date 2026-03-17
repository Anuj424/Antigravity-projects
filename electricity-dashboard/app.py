import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import time

from data import (
    load_csv, get_kpis,
    consumption_by_circle, consumption_by_division, consumption_by_sdo, consumption_detail,
    revenue_by_month, revenue_by_circle, revenue_detail,
    consumers_by_tariff, consumers_by_circle, consumer_detail,
    aging_overview, aging_by_circle, aging_detail,
)
from drilldown import DrillDown

# ─── Page Config ─────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="ElectroDash - Advanced Power Analytics",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ──────────────────────────────────────────────────────────────

st.markdown("""
<style>
    [data-testid="stAppViewContainer"] {
        background-color: #050511;
        color: #ffffff;
    }
    [data-testid="stSidebar"] {
        background-color: rgba(15, 23, 42, 0.6);
        border-right: 1px solid rgba(255, 255, 255, 0.08);
    }
    h1, h2, h3, h4, h5, h6, .stMarkdown, p, span {
        color: #e2e8f0;
    }
    .stButton>button {
        background: linear-gradient(135deg, #0ea5e9, #0284c7);
        color: white;
        border: none;
        border-radius: 10px;
        transition: transform 0.2s, box-shadow 0.2s;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 20px rgba(14, 165, 233, 0.3);
        color: white;
    }
    .stMetric {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 20px;
    }
</style>
""", unsafe_allow_html=True)

# ─── Shared Chart Layout Helper ─────────────────────────────────────────────

CHART_LAYOUT = dict(
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    margin=dict(l=0, r=0, t=10, b=0),
    font=dict(color="#94a3b8"),
)

def dark_layout(fig, show_xgrid=False, show_ygrid=True):
    fig.update_layout(
        **CHART_LAYOUT,
        xaxis=dict(showgrid=show_xgrid, gridcolor='rgba(255,255,255,0.05)'),
        yaxis=dict(showgrid=show_ygrid, gridcolor='rgba(255,255,255,0.05)'),
    )
    return fig

# ─── Formatting helpers ─────────────────────────────────────────────────────

def fmt_kwh(val):
    if val >= 1e9:
        return f"{val/1e9:.2f} GWh"
    if val >= 1e6:
        return f"{val/1e6:.2f} MWh"
    return f"{val:,.0f} kWh"

def fmt_currency(val):
    if val >= 1e7:
        return f"₹{val/1e7:.2f} Cr"
    if val >= 1e5:
        return f"₹{val/1e5:.2f} L"
    return f"₹{val:,.0f}"

# ─── Session State Init ─────────────────────────────────────────────────────

if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
if 'board' not in st.session_state:
    st.session_state['board'] = ""
if 'email' not in st.session_state:
    st.session_state['email'] = ""

# ═════════════════════════════════════════════════════════════════════════════
#  LOGIN
# ═════════════════════════════════════════════════════════════════════════════

def login():
    st.markdown(
        "<h1 style='text-align:center; color:#0ea5e9; font-size:3rem;'>⚡ ElectroDash</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='text-align:center; color:#94a3b8; margin-bottom:2rem;'>"
        "Enter your credentials to access the portal</p>",
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("login_form"):
            board = st.selectbox(
                "Electricity Board",
                ["Select your board", "National Power Grid",
                 "State Electricity Corp", "Metro Power Supply"],
            )
            email = st.text_input("Email Address", placeholder="admin@electrodash.com")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            submit = st.form_submit_button("Sign In to Dashboard", use_container_width=True)

            if submit:
                if board == "Select your board":
                    st.error("Please select an Electricity Board.")
                elif not email or not password:
                    st.error("Please enter both email and password.")
                else:
                    st.session_state['logged_in'] = True
                    st.session_state['board'] = board
                    st.session_state['email'] = email
                    st.rerun()

def logout():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()


# ═════════════════════════════════════════════════════════════════════════════
#  CHART SECTIONS — each with full drill-down on real data
# ═════════════════════════════════════════════════════════════════════════════

# ─── 1. Consumption ──────────────────────────────────────────────────────────

def render_consumption(df):
    dd = DrillDown("consumption")
    st.subheader("⚡ Power Consumption by Region")
    dd.render_breadcrumbs("All Circles")

    if dd.level == 0:
        agg = consumption_by_circle(df)
        fig = px.bar(agg, x='CIRCLE_NAME', y='BILLED_UNIT_KWH',
                     color_discrete_sequence=['#0ea5e9'],
                     labels={"CIRCLE_NAME": "Circle", "BILLED_UNIT_KWH": "kWh"})
        fig.update_traces(marker_cornerradius=6)
        dark_layout(fig)
        event = st.plotly_chart(fig, use_container_width=True,
                                on_select="rerun", key="chart_consumption_0")
        dd.handle_selection(event, label_key="x", max_level=2)

    elif dd.level == 1:
        circle = dd.path[0]
        agg = consumption_by_division(df, circle)
        fig = px.bar(agg, x='DIV_NAME', y='BILLED_UNIT_KWH',
                     color_discrete_sequence=['#14b8a6'],
                     labels={"DIV_NAME": "Division", "BILLED_UNIT_KWH": "kWh"})
        fig.update_traces(marker_cornerradius=6)
        dark_layout(fig)
        event = st.plotly_chart(fig, use_container_width=True,
                                on_select="rerun", key="chart_consumption_1")
        dd.handle_selection(event, label_key="x", max_level=2)

    else:
        circle, division = dd.path[0], dd.path[1]
        # Show SDO-level bar + table
        agg = consumption_by_sdo(df, circle, division)
        fig = px.bar(agg, x='SDO_NAME', y='BILLED_UNIT_KWH',
                     color_discrete_sequence=['#8b5cf6'],
                     labels={"SDO_NAME": "SDO", "BILLED_UNIT_KWH": "kWh"})
        fig.update_traces(marker_cornerradius=6)
        dark_layout(fig)
        st.plotly_chart(fig, use_container_width=True, key="chart_consumption_2")
        st.caption(f"🔽 Individual records for {circle} › {division}")
        detail = consumption_detail(df, circle, division)
        st.dataframe(detail, use_container_width=True, hide_index=True)


# ─── 2. Revenue ──────────────────────────────────────────────────────────────

def render_revenue(df):
    dd = DrillDown("revenue")
    st.subheader("💰 Revenue (Charges) Trend")
    dd.render_breadcrumbs("All Months")

    if dd.level == 0:
        agg = revenue_by_month(df)
        fig = px.area(agg, x='BILL_MONTH', y='CURR_CYC_CHARGES', markers=True,
                      color_discrete_sequence=['#0ea5e9'],
                      labels={"BILL_MONTH": "Month", "CURR_CYC_CHARGES": "Charges (₹)"})
        dark_layout(fig)
        event = st.plotly_chart(fig, use_container_width=True,
                                on_select="rerun", key="chart_revenue_0")
        dd.handle_selection(event, label_key="x", max_level=2)

    elif dd.level == 1:
        month = dd.path[0]
        agg = revenue_by_circle(df, month)
        fig = px.bar(agg, x='CIRCLE_NAME', y='CURR_CYC_CHARGES',
                     color_discrete_sequence=['#f59e0b'],
                     labels={"CIRCLE_NAME": "Circle", "CURR_CYC_CHARGES": "Charges (₹)"})
        fig.update_traces(marker_cornerradius=6)
        dark_layout(fig)
        event = st.plotly_chart(fig, use_container_width=True,
                                on_select="rerun", key="chart_revenue_1")
        dd.handle_selection(event, label_key="x", max_level=2)

    else:
        month, circle = dd.path[0], dd.path[1]
        st.caption(f"🔽 Bills for {circle} in {month}")
        detail = revenue_detail(df, month, circle)
        st.dataframe(detail, use_container_width=True, hide_index=True)


# ─── 3. Consumer Demographics ────────────────────────────────────────────────

def render_consumers(df):
    dd = DrillDown("consumers")
    st.subheader("👥 Consumer Demographics")
    dd.render_breadcrumbs("All Tariff Types")

    if dd.level == 0:
        agg = consumers_by_tariff(df)
        fig = px.bar(agg, x='TARIFF_LABEL', y='Count',
                     color_discrete_sequence=['#8b5cf6'],
                     labels={"TARIFF_LABEL": "Tariff Type", "Count": "Consumers"})
        fig.update_traces(marker_cornerradius=6)
        dark_layout(fig)
        event = st.plotly_chart(fig, use_container_width=True,
                                on_select="rerun", key="chart_consumer_0")
        dd.handle_selection(event, label_key="x", max_level=2)

    elif dd.level == 1:
        tariff = dd.path[0]
        agg = consumers_by_circle(df, tariff)
        fig = px.bar(agg, x='CIRCLE_NAME', y='Count',
                     color_discrete_sequence=['#14b8a6'],
                     labels={"CIRCLE_NAME": "Circle", "Count": "Consumers"})
        fig.update_traces(marker_cornerradius=6)
        dark_layout(fig)
        event = st.plotly_chart(fig, use_container_width=True,
                                on_select="rerun", key="chart_consumer_1")
        dd.handle_selection(event, label_key="x", max_level=2)

    else:
        tariff, circle = dd.path[0], dd.path[1]
        st.caption(f"🔽 {tariff} consumers in {circle}")
        detail = consumer_detail(df, tariff, circle)
        st.dataframe(detail, use_container_width=True, hide_index=True)


# ─── 4. Payment Aging ────────────────────────────────────────────────────────

def render_aging(df):
    dd = DrillDown("aging")
    st.subheader("⏳ Payment Aging Distribution")
    dd.render_breadcrumbs("Overview")

    if dd.level == 0:
        agg = aging_overview(df)
        fig = px.pie(agg, values='Count', names='AGING_BUCKET', hole=0.7,
                     color_discrete_sequence=['#10b981', '#0ea5e9', '#f59e0b',
                                              '#ef4444', '#8b5cf6'])
        fig.update_layout(**CHART_LAYOUT,
                          legend=dict(orientation="v", yanchor="top", y=1,
                                      xanchor="left", x=1.1))
        event = st.plotly_chart(fig, use_container_width=True,
                                on_select="rerun", key="chart_aging_0")
        dd.handle_selection(event, label_key="label", max_level=2)

    elif dd.level == 1:
        bucket = dd.path[0]
        agg = aging_by_circle(df, bucket)
        fig = px.bar(agg, x='CIRCLE_NAME', y='Count', text='Total_Charges',
                     color_discrete_sequence=['#ef4444'],
                     labels={"CIRCLE_NAME": "Circle", "Count": "Accounts"})
        fig.update_traces(marker_cornerradius=6)
        dark_layout(fig)
        event = st.plotly_chart(fig, use_container_width=True,
                                on_select="rerun", key="chart_aging_1")
        dd.handle_selection(event, label_key="x", max_level=2)

    else:
        bucket, circle = dd.path[0], dd.path[1]
        st.caption(f"🔽 {bucket} accounts in {circle}")
        detail = aging_detail(df, bucket, circle)
        st.dataframe(detail, use_container_width=True, hide_index=True)


# ═════════════════════════════════════════════════════════════════════════════
#  DASHBOARD
# ═════════════════════════════════════════════════════════════════════════════

def dashboard():
    # Load data once
    df = load_csv()
    kpis = get_kpis(df)

    # Sidebar
    with st.sidebar:
        st.markdown("<h2 style='color:#0ea5e9;'>⚡ ElectroDash</h2>", unsafe_allow_html=True)
        st.markdown("---")
        st.markdown(f"**👤 User:** {st.session_state['email'].split('@')[0]}")
        st.markdown(f"**🏢 Board:** {st.session_state['board']}")
        st.markdown(f"**📊 Records:** {len(df):,}")
        st.markdown("---")
        st.button("Log Out", on_click=logout, use_container_width=True)

    # Header
    st.title(st.session_state['board'])
    st.markdown(
        f"<p style='color:#94a3b8;'>{time.strftime('%A, %B %d, %Y')} &nbsp;•&nbsp; "
        f"Data source: Sample_Data.csv ({len(df):,} records)</p>",
        unsafe_allow_html=True,
    )

    # KPI Metric Cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Total Consumers", f"{kpis['total_consumers']:,}")
    with c2:
        st.metric("Total Consumption", fmt_kwh(kpis['total_kwh']))
    with c3:
        st.metric("Total Revenue", fmt_currency(kpis['total_revenue']))
    with c4:
        st.metric("⚠️ High Aging (>12 mo)", f"{kpis['high_aging']:,}")

    st.markdown("---")

    # Charts — 2 × 2 grid, each with drill-down
    left, right = st.columns(2)
    with left:
        render_consumption(df)
    with right:
        render_revenue(df)

    left2, right2 = st.columns(2)
    with left2:
        render_consumers(df)
    with right2:
        render_aging(df)


# ═════════════════════════════════════════════════════════════════════════════
#  ROUTING
# ═════════════════════════════════════════════════════════════════════════════

if not st.session_state['logged_in']:
    login()
else:
    dashboard()
