# Create a SQLite database from the Olist CSV files
# How to run (from the mcp_server folder): poetry run python ../scripts/build_db.py

import os
import sqlite3

import pandas as pd

# project folder, based on where this file is
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_DIR = os.path.join(PROJECT_DIR, "dataset")
DB_PATH = os.path.join(PROJECT_DIR, "mcp_server", "data", "olist.db")

# table name : (csv file name, columns we use)
TABLES = {
    "orders": (
        "olist_orders_dataset.csv",
        ["order_id", "customer_id", "order_status", "order_purchase_timestamp",
         "order_delivered_customer_date", "order_estimated_delivery_date"],
    ),
    "order_items": (
        "olist_order_items_dataset.csv",
        ["order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value"],
    ),
    "order_payments": (
        "olist_order_payments_dataset.csv",
        ["order_id", "payment_sequential", "payment_type", "payment_installments", "payment_value"],
    ),
    "order_reviews": (
        "olist_order_reviews_dataset.csv",
        ["review_id", "order_id", "review_score", "review_comment_title",
         "review_comment_message", "review_creation_date"],
    ),
    "products": (
        "olist_products_dataset.csv",
        ["product_id", "product_category_name", "product_photos_qty", "product_weight_g",
         "product_length_cm", "product_height_cm", "product_width_cm"],
    ),
    "sellers": (
        "olist_sellers_dataset.csv",
        ["seller_id", "seller_city", "seller_state"],
    ),
    "customers": (
        "olist_customers_dataset.csv",
        ["customer_id", "customer_city", "customer_state"],
    ),
    "category_translation": (
        "product_category_name_translation.csv",
        ["product_category_name", "product_category_name_english"],
    ),
}

# indexes on the columns we search often
INDEXES = [
    ("orders", "order_id"),
    ("orders", "customer_id"),
    ("order_items", "order_id"),
    ("order_items", "product_id"),
    ("order_items", "seller_id"),
    ("order_payments", "order_id"),
    ("order_reviews", "order_id"),
    ("products", "product_id"),
    ("products", "product_category_name"),
    ("sellers", "seller_id"),
    ("customers", "customer_id"),
]


def check_csv_files():
    # check that all files exist first, so the error is clear
    missing_files = []
    for file_name, columns in TABLES.values():
        if not os.path.exists(os.path.join(CSV_DIR, file_name)):
            missing_files.append(file_name)

    if missing_files:
        print("These files are missing in", CSV_DIR)
        for file_name in missing_files:
            print("-", file_name)
        raise SystemExit(1)


def build_database():
    check_csv_files()
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    # delete the old database so the data is not duplicated
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)

    for table_name, (file_name, columns) in TABLES.items():
        df = pd.read_csv(os.path.join(CSV_DIR, file_name), usecols=columns)

        if table_name == "products":
            # some number columns have empty values, Int64 keeps them from becoming 1.0
            for column in ["product_photos_qty", "product_weight_g", "product_length_cm",
                           "product_height_cm", "product_width_cm"]:
                df[column] = df[column].astype("Int64")

        df.to_sql(table_name, conn, index=False)
        print(table_name, "->", len(df), "rows")

    for table_name, column in INDEXES:
        conn.execute(f"CREATE INDEX idx_{table_name}_{column} ON {table_name} ({column})")

    conn.commit()
    conn.close()

    size_mb = os.path.getsize(DB_PATH) / 1_000_000
    print()
    print("Database created:", DB_PATH)
    print("Size:", round(size_mb, 1), "MB")


if __name__ == "__main__":
    build_database()
