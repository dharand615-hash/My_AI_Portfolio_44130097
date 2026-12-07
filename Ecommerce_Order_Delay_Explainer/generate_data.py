
import csv
import json
from pathlib import Path
from datetime import date, timedelta

# Project data folder
DATA_FOLDER = Path("data")
DATA_FOLDER.mkdir(exist_ok=True)

# Sample values
cities = ["Chennai", "Bangalore", "Mumbai", "Hyderabad", "Delhi"]
couriers = ["Blue Dart", "DTDC", "Delhivery", "India Post", "Ecom Express"]
products = ["Laptop", "Mobile", "Headphones", "Keyboard", "Smart Watch"]

reasons = [
    "Heavy rain affected transportation",
    "Traffic congestion on delivery route",
    "Courier delivery capacity shortage",
    "Incorrect delivery address",
    "Warehouse processing delay",
    "Product inventory shortage",
    "Customer unavailable during delivery"
]

categories = [
    "Weather", "Traffic", "Courier Capacity",
    "Address Issue", "Warehouse Processing",
    "Inventory Issue", "Customer Unavailable"
]

orders = []

# Generate 140 synthetic orders
for i in range(1, 141):

    order_date = date(2026, 11, 15) + timedelta(days=i % 20)
    promised_date = order_date + timedelta(days=5)

    pattern = i % 10

    if pattern <= 5:
        delivered_date = promised_date + timedelta(days=pattern - 2)
        status = "Delayed" if delivered_date > promised_date else "Delivered"
        reason = reasons[i % len(reasons)] if status == "Delayed" else "No delay"
        category = categories[i % len(categories)] if status == "Delayed" else "Other"

    elif pattern == 6:
        delivered_date = promised_date + timedelta(days=3)
        status = "Delayed"
        reason = reasons[i % len(reasons)]
        category = categories[i % len(categories)]

    elif pattern == 7:
        delivered_date = None
        promised_date = date(2026, 11, 20)
        status = "Overdue"
        reason = reasons[i % len(reasons)]
        category = categories[i % len(categories)]

    elif pattern == 8:
        delivered_date = None
        promised_date = date(2026, 12, 20)
        status = "Pending"
        reason = "Shipment is in transit"
        category = "Other"

    else:
        delivered_date = promised_date - timedelta(days=1)
        status = "Delivered"
        reason = "No delay"
        category = "Other"

    delay_days = 0

    if delivered_date:
        delay_days = max(
            0, (delivered_date - promised_date).days
        )

    order = {
        "order_id": f"ORD{i:04d}",
        "customer_id": f"CUST{i:04d}",
        "customer_name": f"Customer {i:03d}",
        "customer_email": "",
        "city": cities[i % len(cities)],
        "courier": couriers[i % len(couriers)],
        "tracking_id": f"TRK{i:06d}",
        "product_name": products[i % len(products)],
        "order_amount": 500 + (i * 125) % 10000,
        "payment_status": "Paid" if i % 3 else "COD",
        "order_date": order_date.isoformat(),
        "promised_date": promised_date.isoformat(),
        "delivered_date": delivered_date.isoformat() if delivered_date else "",
        "delivery_status": status,
        "delay_days": delay_days,
        "delay_reason": reason,
        "delay_category": category,
        "last_updated": date(2026, 12, 7).isoformat()
    }

    orders.append(order)

# Save JSON
with open(DATA_FOLDER / "orders.json", "w", encoding="utf-8") as file:
    json.dump(orders, file, indent=4)

# Save CSV
with open(DATA_FOLDER / "orders.csv", "w", newline="", encoding="utf-8-sig") as file:
    writer = csv.DictWriter(file, fieldnames=orders[0].keys())
    writer.writeheader()
    writer.writerows(orders)

print("Dataset generated successfully!")
print("Total orders:", len(orders))
print("JSON saved: data/orders.json")
print("CSV saved: data/orders.csv")
