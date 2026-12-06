

import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="AMLSim | Financial Crime Analytics",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- PROFESSIONAL THEME ----------------
st.markdown("""
<style>
    .stApp {
        background-color: #0B1120;
        color: #E5E7EB;
    }

    [data-testid="stSidebar"] {
        background-color: #111827;
        border-right: 1px solid #263244;
    }

    [data-testid="stMetric"] {
        background-color: #172235;
        border: 1px solid #29384F;
        padding: 18px;
        border-radius: 12px;
    }

    [data-testid="stMetricLabel"] {
        color: #A8B5C8;
    }

    [data-testid="stMetricValue"] {
        color: #F8FAFC;
    }

    h1, h2, h3 {
        color: #F8FAFC;
    }

    div[data-testid="stPlotlyChart"] {
        background-color: #111827;
        border: 1px solid #263244;
        border-radius: 12px;
        padding: 8px;
    }

    div[data-testid="stDataFrame"] {
        border: 1px solid #263244;
        border-radius: 10px;
    }

    div[data-testid="stDownloadButton"] button {
        background-color: #2563EB;
        color: white;
        border-radius: 8px;
        border: none;
    }
</style>
""", unsafe_allow_html=True)

# ---------------- HEADER ----------------
st.title("🔎 AMLSim Financial Crime Analytics")
st.caption(
    "Synthetic transaction simulation • "
    "Anti-Money Laundering analytics and monitoring"
)

# ---------------- DATA PATHS ----------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "outputs" / "sample"


@st.cache_data
def load_csv(filename):
    path = DATA_DIR / filename

    if not path.exists():
        return pd.DataFrame()

    try:
        return pd.read_csv(path, skip_blank_lines=True)
    except (pd.errors.ParserError, UnicodeDecodeError, OSError) as error:
        st.error(f"Could not read {filename}: {error}")
        return pd.DataFrame()


transactions = load_csv("transactions.csv")
accounts = load_csv("accounts.csv")
alerts = load_csv("alert_transactions.csv")
alert_accounts = load_csv("alert_accounts.csv")
sar_accounts = load_csv("sar_accounts.csv")

if transactions.empty:
    st.error(
        "Transactions file is missing or empty: "
        f"{DATA_DIR / 'transactions.csv'}"
    )
    st.stop()

# ---------------- CLEAN DATA ----------------
for dataframe in [
    transactions, accounts, alerts, alert_accounts, sar_accounts
]:
    dataframe.columns = dataframe.columns.astype(str).str.strip()

if "base_amt" in transactions.columns:
    transactions["base_amt"] = pd.to_numeric(
        transactions["base_amt"], errors="coerce"
    )

if "is_sar" in transactions.columns:
    transactions["is_sar"] = (
        transactions["is_sar"]
        .astype(str)
        .str.strip()
        .str.lower()
        .eq("true")
    )

if "tran_timestamp" in transactions.columns:
    transactions["tran_timestamp"] = pd.to_datetime(
        transactions["tran_timestamp"],
        errors="coerce",
        utc=True
    )

# ---------------- SIDEBAR FILTERS ----------------
st.sidebar.title("⚙️ Dashboard Controls")
st.sidebar.caption("Filter the simulated transaction data")

if "tx_type" in transactions.columns:
    tx_types = sorted(
        transactions["tx_type"].dropna().unique().tolist()
    )

    selected_types = st.sidebar.multiselect(
        "Transaction type",
        options=tx_types,
        default=tx_types
    )

    filtered = transactions[
        transactions["tx_type"].isin(selected_types)
    ].copy()
else:
    filtered = transactions.copy()

if "tran_timestamp" in filtered.columns:
    valid_dates = filtered["tran_timestamp"].dropna()

    if not valid_dates.empty:
        start_date = valid_dates.min().date()
        end_date = valid_dates.max().date()

        date_range = st.sidebar.date_input(
            "Transaction date range",
            value=(start_date, end_date)
        )

        if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
            start, end = date_range

            if start and end:
                filtered = filtered[
                    filtered["tran_timestamp"].dt.date.between(start, end)
                ]

st.sidebar.divider()
st.sidebar.caption("AMLSim • Educational analytics project")

# ---------------- KPI CALCULATIONS ----------------
total_transactions = len(filtered)

if "acct_id" in accounts.columns:
    total_accounts = accounts["acct_id"].nunique()
elif "ACCOUNT_ID" in accounts.columns:
    total_accounts = accounts["ACCOUNT_ID"].nunique()
else:
    total_accounts = len(accounts)

total_value = (
    filtered["base_amt"].sum()
    if "base_amt" in filtered.columns
    else 0
)

sar_transactions = (
    int(filtered["is_sar"].sum())
    if "is_sar" in filtered.columns
    else 0
)

# ---------------- KPI CARDS ----------------
st.subheader("📊 Overview")

k1, k2, k3, k4 = st.columns(4, gap="medium")

with k1:
    st.metric(
        label="📊 Total Transactions",
        value=f"{total_transactions:,}"
    )

with k2:
    st.metric(
        label="🏦 Total Accounts",
        value=f"{total_accounts:,}"
    )

with k3:
    st.metric(
        label="💸 Transaction Value",
        value=f"{total_value / 1_000_000:.2f}M",
        help=f"Full value: {total_value:,.2f}"
    )

with k4:
    st.metric(
        label="🚨 SAR-Flagged Transactions",
        value=f"{sar_transactions:,}",
        help="Transactions with a SAR flag in the simulation"
    )

st.caption("Transaction KPIs reflect the current filters. Account count covers the loaded account dataset.")
st.divider()

# ---------------- CHART STYLE HELPER ----------------
def style_chart(fig, height=360):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#111827",
        plot_bgcolor="#111827",
        font=dict(
            family="Arial",
            size=12,
            color="#E5E7EB"
        ),
        title_font=dict(
            size=18,
            color="#F8FAFC"
        ),
        margin=dict(l=20, r=20, t=65, b=25),
        height=height,
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            borderwidth=0
        ),
        xaxis=dict(
            showgrid=False,
            zeroline=False
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="#263244",
            zeroline=False
        )
    )
    return fig

# ---------------- TRANSACTION CHARTS ----------------
st.subheader("📈 Transaction Analytics")

left, right = st.columns(2, gap="large")

with left:
    st.markdown("#### Transactions by Type")

    if "tx_type" in filtered.columns and not filtered.empty:
        type_counts = (
            filtered["tx_type"]
            .value_counts()
            .rename_axis("Transaction Type")
            .reset_index(name="Count")
        )

        fig = px.bar(
            type_counts,
            x="Transaction Type",
            y="Count",
            color="Transaction Type",
            text="Count",
            color_discrete_sequence=[
                "#38BDF8",
                "#818CF8",
                "#34D399",
                "#FBBF24",
                "#F87171"
            ]
        )

        fig.update_traces(
            textposition="outside",
            marker_line_width=0,
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Transactions: %{y:,}"
                "<extra></extra>"
            )
        )

        fig.update_layout(showlegend=False)
        fig = style_chart(fig)
        st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("No transaction-type data for the selected filters.")

with right:
    st.markdown("#### Transaction Amount Distribution")

    if "base_amt" in filtered.columns:
        amount_data = filtered.dropna(subset=["base_amt"])

        if not amount_data.empty:
            fig = px.histogram(
                amount_data,
                x="base_amt",
                nbins=40,
                color_discrete_sequence=["#38BDF8"],
                labels={"base_amt": "Transaction Amount"}
            )

            fig.update_traces(
                marker_line_width=0,
                hovertemplate=(
                    "Amount range: %{x}<br>"
                    "Transactions: %{y:,}"
                    "<extra></extra>"
                )
            )

            fig.update_layout(
                bargap=0.08,
                showlegend=False,
                xaxis_title="Transaction Amount",
                yaxis_title="Number of Transactions"
            )

            fig = style_chart(fig)
            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No transaction amounts available for these filters.")
    else:
        st.info("Transaction amount data is unavailable.")

# ---------------- TIME SERIES CHARTS ----------------
st.divider()
st.subheader("🕒 Transaction Activity Over Time")

if "tran_timestamp" in filtered.columns:
    time_data = filtered.dropna(subset=["tran_timestamp"]).copy()

    if not time_data.empty:
        time_data["Date"] = time_data["tran_timestamp"].dt.date

        aggregations = {}

        if "tran_id" in time_data.columns:
            aggregations["Transactions"] = ("tran_id", "count")
        else:
            aggregations["Transactions"] = ("tran_timestamp", "count")

        if "base_amt" in time_data.columns:
            aggregations["Transaction Value"] = ("base_amt", "sum")

        daily = (
            time_data.groupby("Date")
            .agg(**aggregations)
            .reset_index()
            .sort_values("Date")
        )

        chart1, chart2 = st.columns(2, gap="large")

        with chart1:
            fig = px.line(
                daily,
                x="Date",
                y="Transactions",
                markers=True,
                color_discrete_sequence=["#38BDF8"],
                title="Daily Transaction Volume"
            )

            fig.update_traces(
                line_width=3,
                marker_size=6,
                hovertemplate=(
                    "Date: %{x}<br>"
                    "Transactions: %{y:,}"
                    "<extra></extra>"
                )
            )

            fig = style_chart(fig)
            st.plotly_chart(fig, use_container_width=True)

        with chart2:
            if "Transaction Value" in daily.columns:
                fig = px.line(
                    daily,
                    x="Date",
                    y="Transaction Value",
                    markers=True,
                    color_discrete_sequence=["#34D399"],
                    title="Daily Transaction Value"
                )

                fig.update_traces(
                    line_width=3,
                    marker_size=6,
                    hovertemplate=(
                        "Date: %{x}<br>"
                        "Transaction Value: %{y:,.2f}"
                        "<extra></extra>"
                    )
                )

                fig = style_chart(fig)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Transaction value data is unavailable.")

    else:
        st.info("No valid timestamps for the selected filters.")
else:
    st.info("Transaction timestamp data is unavailable.")

st.divider()

# ---------------- ALERT ANALYSIS ----------------
st.subheader("🚩 Alert Analysis")
st.caption("Generated simulation alerts are indicators for investigation, not proof of crime.")

a1, a2 = st.columns(2, gap="medium")

with a1:
    st.metric(
        "Alert Transaction Rows",
        f"{len(alerts):,}"
    )

with a2:
    st.metric(
        "Alert Account Rows",
        f"{len(alert_accounts):,}"
    )

if not alerts.empty:
    st.markdown("#### Alert Transactions")
    st.dataframe(
        alerts.head(100),
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No alert transaction records were loaded.")

if not alert_accounts.empty:
    st.markdown("#### Alert Accounts")
    st.dataframe(
        alert_accounts.head(100),
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No alert account records were loaded.")

# ---------------- SAR ACCOUNT DATA ----------------
st.divider()
st.subheader("📋 SAR Account Data")

if not sar_accounts.empty:
    st.dataframe(
        sar_accounts.head(100),
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No SAR account records were loaded from sar_accounts.csv.")

# ---------------- TRANSACTION EXPLORER ----------------
st.divider()
st.subheader("🔍 Transaction Explorer")
st.caption("Showing up to 500 rows matching your current filters.")

st.dataframe(
    filtered.head(500),
    use_container_width=True,
    hide_index=True
)

st.download_button(
    label="⬇️ Download Filtered Transactions",
    data=filtered.to_csv(index=False).encode("utf-8"),
    file_name="filtered_transactions.csv",
    mime="text/csv"
)

# ---------------- FOOTER ----------------
st.divider()
st.caption(
    "AMLSim Financial Crime Analytics | Educational project using synthetic data. "
    "Alerts and SAR flags are simulation outputs, not proof of real-world financial crime."
)
