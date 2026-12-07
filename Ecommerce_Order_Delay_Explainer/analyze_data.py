
import pandas as pd
from pathlib import Path

# --------------------------------
# 1. File locations
# --------------------------------

DATA_FOLDER = Path("data")
INPUT_FILE = DATA_FOLDER / "orders.csv"

# --------------------------------
# 2. Required dataset columns
# --------------------------------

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

# --------------------------------
# 3. Load CSV dataset
# --------------------------------

print("\nLoading order dataset...")

if not INPUT_FILE.exists():
    raise FileNotFoundError(
        "orders.csv not found. Run generate_data.py first."
    )

df = pd.read_csv(INPUT_FILE)

print("Dataset loaded successfully!")
print("Original records:", len(df))

# --------------------------------
# 4. Validate columns
# --------------------------------

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

df = df[required_columns].copy()

# --------------------------------
# 5. Check duplicate order IDs
# --------------------------------

duplicate_count = df["order_id"].duplicated().sum()

print("Duplicate order IDs:", duplicate_count)

if duplicate_count > 0:
    print("Removing duplicate order IDs...")
    df = df.drop_duplicates(
        subset="order_id",
        keep="first"
    )

# --------------------------------
# 6. Convert date columns
# --------------------------------

date_columns = [
    "order_date",
    "promised_date",
    "delivered_date",
    "last_updated"
]

for column in date_columns:
    df[column] = pd.to_datetime(
        df[column],
        errors="coerce"
    )

# Required dates cannot be empty
if df[["order_date", "promised_date"]].isna().any().any():
    raise ValueError(
        "Some orders have invalid order or promised dates."
    )

# --------------------------------
# 7. Calculate delivery delay
# --------------------------------

today = pd.Timestamp.today().normalize()

def calculate_delay(row):

    promised = row["promised_date"]
    delivered = row["delivered_date"]

    # Delivered orders
    if pd.notna(delivered):

        difference = (delivered - promised).days

        if difference < 0:
            return difference, "Early"

        elif difference == 0:
            return 0, "On-time"

        else:
            return difference, "Delayed"

    # Orders not yet delivered
    if promised < today:
        overdue_days = (today - promised).days
        return overdue_days, "Overdue"

    return 0, "Pending"


results = df.apply(
    calculate_delay,
    axis=1,
    result_type="expand"
)

df["delay_days"] = results[0].astype(int)
df["delivery_status"] = results[1]

# --------------------------------
# 8. Display order statistics
# --------------------------------

print("\nDELIVERY SUMMARY")
print("----------------------------")

print("Total Orders:", len(df))

status_counts = df["delivery_status"].value_counts()

for status in [
    "Early",
    "On-time",
    "Delayed",
    "Pending",
    "Overdue"
]:
    print(
        f"{status} Orders:",
        status_counts.get(status, 0)
    )

# --------------------------------
# 9. Calculate overall delay rate
# --------------------------------

delivered = df[
    df["delivery_status"].isin(
        ["Early", "On-time", "Delayed"]
    )
]

delayed = df[
    df["delivery_status"] == "Delayed"
]

delay_rate = (
    len(delayed) / len(delivered) * 100
    if len(delivered) > 0 else 0
)

average_delay = (
    delayed["delay_days"].mean()
    if len(delayed) > 0 else 0
)

print("\nPERFORMANCE")
print("----------------------------")
print(f"Delay Rate: {delay_rate:.2f}%")
print(f"Average Delay: {average_delay:.2f} days")

# --------------------------------
# 10. Courier-wise performance
# --------------------------------

courier_report = df.groupby("courier").agg(
    total_orders=("order_id", "count"),
    delivered_orders=("delivery_status",
                      lambda x: x.isin(
                          ["Early", "On-time", "Delayed"]
                      ).sum()),
    delayed_orders=("delivery_status",
                    lambda x: (x == "Delayed").sum()),
    overdue_orders=("delivery_status",
                    lambda x: (x == "Overdue").sum()),
    pending_orders=("delivery_status",
                    lambda x: (x == "Pending").sum())
).reset_index()

courier_report["delay_rate_percent"] = (
    courier_report["delayed_orders"]
    / courier_report["delivered_orders"].replace(0, pd.NA)
    * 100
).fillna(0)

courier_report.to_csv(
    DATA_FOLDER / "courier_performance.csv",
    index=False
)

# --------------------------------
# 11. City-wise performance
# --------------------------------

city_report = df.groupby("city").agg(
    total_orders=("order_id", "count"),
    delivered_orders=("delivery_status",
                      lambda x: x.isin(
                          ["Early", "On-time", "Delayed"]
                      ).sum()),
    delayed_orders=("delivery_status",
                    lambda x: (x == "Delayed").sum()),
    overdue_orders=("delivery_status",
                    lambda x: (x == "Overdue").sum()),
    pending_orders=("delivery_status",
                    lambda x: (x == "Pending").sum())
).reset_index()

city_report["delay_rate_percent"] = (
    city_report["delayed_orders"]
    / city_report["delivered_orders"].replace(0, pd.NA)
    * 100
).fillna(0)

city_report.to_csv(
    DATA_FOLDER / "city_performance.csv",
    index=False
)

# --------------------------------
# 12. Save processed dataset
# --------------------------------

df.to_csv(
    DATA_FOLDER / "processed_orders.csv",
    index=False
)

# --------------------------------
# 13. Display final results
# --------------------------------

print("\nCOURIER PERFORMANCE")
print(courier_report.to_string(index=False))

print("\nCITY PERFORMANCE")
print(city_report.to_string(index=False))

print("\nBackend processing completed!")
print("Processed file: data/processed_orders.csv")
print("Courier report: data/courier_performance.csv")
print("City report: data/city_performance.csv")
