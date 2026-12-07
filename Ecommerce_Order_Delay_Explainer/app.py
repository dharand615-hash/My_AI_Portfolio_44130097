
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="E-commerce Delay Explainer",
    page_icon="📦",
    layout="wide"
)

# ==========================================
# 2. CUSTOM DESIGN
# ==========================================

st.markdown("""
<style>
.stApp {
    background-color: #f4f7fc;
}
h1, h2, h3 {
    color: #142b4a;
}
[data-testid="stMetric"] {
    background: white;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #e2e8f0;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. REQUIRED COLUMNS
# ==========================================

required_columns = [
    "order_id",
    "customer_id",
    "customer_name",
    "customer_email",
    "city",
    "courier",
    "tracking_id",
    "product_name",
    "order_amount",
    "payment_status",
    "order_date",
    "promised_date",
    "delivered_date",
    "delivery_status",
    "delay_days",
    "delay_reason",
    "delay_category",
    "last_updated"
]

DATA_FOLDER = Path("data")

# ==========================================
# 4. PROCESS DATA
# ==========================================

def process_orders(data):

    data = data.copy()

    for col in [
        "order_date",
        "promised_date",
        "delivered_date",
        "last_updated"
    ]:
        data[col] = pd.to_datetime(
            data[col], errors="coerce"
        )

    if data[["order_date", "promised_date"]].isna().any().any():
        raise ValueError("Invalid order or promised dates found.")

    today = pd.Timestamp.today().normalize()

    def get_status(row):

        promised = row["promised_date"]
        delivered = row["delivered_date"]

        if pd.notna(delivered):

            difference = (delivered - promised).days

            if difference < 0:
                return difference, "Early"

            elif difference == 0:
                return 0, "On-time"

            else:
                return difference, "Delayed"

        if promised < today:
            return (today - promised).days, "Overdue"

        return 0, "Pending"

    results = data.apply(
        get_status,
        axis=1,
        result_type="expand"
    )

    data["delay_days"] = results[0].astype(int)
    data["delivery_status"] = results[1]

    return data


# ==========================================
# 5. LOAD DATA
# ==========================================

st.sidebar.title("📦 Order Explainer")

uploaded_file = st.sidebar.file_uploader(
    "Upload order CSV",
    type=["csv"]
)

if uploaded_file is not None:

    try:
        raw_data = pd.read_csv(uploaded_file)

        missing = [
            col for col in required_columns
            if col not in raw_data.columns
        ]

        if missing:
            st.error(f"Missing columns: {missing}")
            st.stop()

        if raw_data.empty:
            st.error("The uploaded CSV is empty.")
            st.stop()

        if raw_data["order_id"].duplicated().any():
            st.error("Duplicate order IDs found.")
            st.stop()

        df = process_orders(raw_data)

    except Exception as error:
        st.error(f"Unable to process file: {error}")
        st.stop()

else:

    sample_file = DATA_FOLDER / "processed_orders.csv"

    if not sample_file.exists():
        st.error(
            "Sample dataset not found. Run analyze_data.py first."
        )
        st.stop()

    df = pd.read_csv(sample_file)

    for col in ["order_date", "promised_date",
                "delivered_date", "last_updated"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")


# ==========================================
# 6. SIDEBAR NAVIGATION
# ==========================================

page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Order Records", "Delivery Analysis"]
)

st.sidebar.markdown("---")
st.sidebar.caption("AI-18 College Mini Project")


# ==========================================
# 7. DASHBOARD
# ==========================================

if page == "Dashboard":

    st.title("E-commerce Order Delay Explainer")
    st.caption("AI-Powered Delivery Analytics and Customer Communication")

    total = len(df)

    early = (df["delivery_status"] == "Early").sum()
    on_time = (df["delivery_status"] == "On-time").sum()
    delayed = (df["delivery_status"] == "Delayed").sum()
    pending = (df["delivery_status"] == "Pending").sum()
    overdue = (df["delivery_status"] == "Overdue").sum()

    completed = early + on_time + delayed

    delay_rate = (
        delayed / completed * 100
        if completed else 0
    )

    average_delay = (
        df.loc[
            df["delivery_status"] == "Delayed",
            "delay_days"
        ].mean()
        if delayed else 0
    )

    st.markdown("### Delivery Overview")

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Total Orders", total)
    c2.metric("Delivered", completed)
    c3.metric("Delayed", delayed)
    c4.metric("Pending", pending)
    c5.metric("Overdue", overdue)

    st.markdown("---")

    c6, c7 = st.columns(2)

    c6.metric("Overall Delay Rate", f"{delay_rate:.2f}%")
    c7.metric("Average Delay", f"{average_delay:.2f} days")

    st.markdown("---")

    # Courier performance chart
    st.subheader("Courier-wise Delay Analysis")

    courier_data = df.groupby("courier").agg(
        total_orders=("order_id", "count"),
        delayed_orders=(
            "delivery_status",
            lambda x: (x == "Delayed").sum()
        )
    ).reset_index()

    courier_data["delay_rate"] = (
        courier_data["delayed_orders"]
        / courier_data["total_orders"] * 100
    )

    fig1 = px.bar(
        courier_data,
        x="courier",
        y="delay_rate",
        color="delay_rate",
        title="Delay Rate by Courier",
        labels={
            "courier": "Courier",
            "delay_rate": "Delay Rate (%)"
        }
    )

    st.plotly_chart(fig1, use_container_width=True)

    # City performance chart
    st.subheader("City-wise Delay Analysis")

    city_data = df.groupby("city").agg(
        delayed_orders=(
            "delivery_status",
            lambda x: (x == "Delayed").sum()
        ),
        total_orders=("order_id", "count")
    ).reset_index()

    city_data["delay_rate"] = (
        city_data["delayed_orders"]
        / city_data["total_orders"] * 100
    )

    fig2 = px.bar(
        city_data,
        x="city",
        y="delay_rate",
        title="Delay Rate by City",
        labels={
            "city": "City",
            "delay_rate": "Delay Rate (%)"
        }
    )

    st.plotly_chart(fig2, use_container_width=True)

    # Delivery status chart
    st.subheader("Delivery Status Distribution")

    status_data = df["delivery_status"].value_counts().reset_index()
    status_data.columns = ["Status", "Orders"]

    fig3 = px.pie(
        status_data,
        names="Status",
        values="Orders",
        hole=0.4,
        title="Order Status Distribution"
    )

    st.plotly_chart(fig3, use_container_width=True)


# ==========================================
# 8. ORDER RECORDS
# ==========================================

elif page == "Order Records":

    st.title("Order Records")

    selected_status = st.selectbox(
        "Filter by delivery status",
        ["All", "Early", "On-time", "Delayed",
         "Pending", "Overdue"]
    )

    if selected_status != "All":
        filtered = df[
            df["delivery_status"] == selected_status
        ]
    else:
        filtered = df

    st.write("Total displayed orders:", len(filtered))

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

    csv_data = filtered.to_csv(index=False).encode("utf-8")

    st.download_button(
        "Download Order Records",
        data=csv_data,
        file_name="order_records.csv",
        mime="text/csv"
    )


# ==========================================
# 9. DELIVERY ANALYSIS
# ==========================================

elif page == "Delivery Analysis":

    st.title("Delivery Analysis")

    st.subheader("Courier Performance")

    courier_report = df.groupby("courier").agg(
        total_orders=("order_id", "count"),
        delayed_orders=(
            "delivery_status",
            lambda x: (x == "Delayed").sum()
        ),
        overdue_orders=(
            "delivery_status",
            lambda x: (x == "Overdue").sum()
        )
    ).reset_index()

    st.dataframe(
        courier_report,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("City Performance")

    city_report = df.groupby("city").agg(
        total_orders=("order_id", "count"),
        delayed_orders=(
            "delivery_status",
            lambda x: (x == "Delayed").sum()
        ),
        overdue_orders=(
            "delivery_status",
            lambda x: (x == "Overdue").sum()
        )
    ).reset_index()

    st.dataframe(
        city_report,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Delay Categories")

    category_data = df[
        df["delivery_status"] == "Delayed"
    ]["delay_category"].value_counts().reset_index()

    category_data.columns = ["Category", "Count"]

    st.dataframe(
        category_data,
        use_container_width=True,
        hide_index=True
    )


# ==========================================
# 10. FOOTER
# ==========================================

st.markdown("---")
st.caption(
    "E-commerce Order Delay Explainer | AI-18 | Python + Streamlit"
)
