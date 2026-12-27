import pandas as pd

# Load cleaned orders
orders = pd.read_csv("cleaned_delivered_orders.csv")

# Load cost files
rider_costs = pd.read_csv("cost_rider_by_hour.csv")
stores = pd.read_csv("stores.csv")
cost_sheet = pd.read_json("cost_sheet.json", typ="series")

# Keep orders since launch
orders = orders[orders["since_launch"] == True].copy()

# Convert date
orders["created_at"] = pd.to_datetime(orders["created_at"])
orders["order_date"] = orders["created_at"].dt.date

# Merge rider costs
orders = orders.merge(rider_costs, on="hour", how="left")

# Merge store information
orders = orders.merge(
    stores[["store_id", "night_enabled"]],
    on="store_id",
    how="left"
)

# Calculate net revenue
orders["net_revenue"] = (
    (orders["gmv"] - orders["discount"])
    * cost_sheet["gross_margin_on_goods"]
    + orders["delivery_fee"]
)

# Calculate packaging cost
orders["packaging_cost"] = cost_sheet["packaging_cost_per_order"]

# Calculate store-night order counts
night_orders = orders[
    orders["hour"].between(0, 3)
    & (orders["night_enabled"] == True)
].copy()

store_night_counts = (
    night_orders.groupby(["store_id", "order_date"])
    .size()
    .reset_index(name="store_night_orders")
)

orders = orders.merge(
    store_night_counts,
    on=["store_id", "order_date"],
    how="left"
)

orders["store_night_orders"] = (
    orders["store_night_orders"].fillna(0)
)

# Allocate store operating cost
orders["night_store_cost"] = 0.0

night_mask = (
    orders["hour"].between(0, 3)
    & (orders["night_enabled"] == True)
)

orders.loc[night_mask, "night_store_cost"] = (
    cost_sheet["night_store_cost_per_store_per_night_inr"]
    / orders.loc[night_mask, "store_night_orders"]
)

# Calculate contribution margin
orders["contribution_margin"] = (
    orders["net_revenue"]
    - orders["rider_cost_per_order"]
    - orders["packaging_cost"]
    - orders["night_store_cost"]
)

# Create delivery performance column
orders["on_time"] = (
    orders["delivered_minutes"] <= orders["promised_minutes"]
)

# Save final dashboard dataset
orders.to_csv("powerbi_dashboard_data.csv", index=False)

print("\nDASHBOARD DATASET CREATED")
print("Total rows:", len(orders))
print("Total columns:", len(orders.columns))
print("\nFinal columns:")
print(orders.columns.tolist())

print("\nFile saved as powerbi_dashboard_data.csv")