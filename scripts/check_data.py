# Check the database before building the tools
# How to run (from the mcp_server folder): poetry run python ../scripts/check_data.py

import os
import sqlite3

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(PROJECT_DIR, "mcp_server", "data", "olist.db")
REPORT_PATH = os.path.join(PROJECT_DIR, "docs", "data_check_report.txt")

# all results are kept here, then written to a file at the end
report_lines = []


def show(text):
    print(text)
    report_lines.append(text)


def run_query(conn, title, query):
    show("")
    show("== " + title + " ==")
    for row in conn.execute(query):
        show(" | ".join(str(value) for value in row))


def check_tables(conn):
    tables = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()

    for (table_name,) in tables:
        total_rows = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
        show("")
        show(f"== Table {table_name}: {total_rows} rows ==")

        # PRAGMA table_info gives column info, the column name is the 2nd value
        for column_info in conn.execute(f"PRAGMA table_info({table_name})").fetchall():
            column = column_info[1]
            column_type = column_info[2]
            empty = conn.execute(
                f"SELECT COUNT(*) FROM {table_name} WHERE {column} IS NULL"
            ).fetchone()[0]
            show(f"- {column} ({column_type}), empty: {empty}")


def main():
    if not os.path.exists(DB_PATH):
        print("Database not found. Run build_db.py first.")
        raise SystemExit(1)

    conn = sqlite3.connect(DB_PATH)

    # 1. table structure
    check_tables(conn)

    # 2. general data overview
    run_query(conn, "Order status",
              "SELECT order_status, COUNT(*) FROM orders GROUP BY order_status ORDER BY COUNT(*) DESC")
    run_query(conn, "Payment types",
              "SELECT payment_type, COUNT(*) FROM order_payments GROUP BY payment_type ORDER BY COUNT(*) DESC")
    run_query(conn, "Review scores",
              "SELECT review_score, COUNT(*) FROM order_reviews GROUP BY review_score ORDER BY review_score")
    run_query(conn, "First and last order date",
              "SELECT MIN(order_purchase_timestamp), MAX(order_purchase_timestamp) FROM orders")
    run_query(conn, "Lowest, highest, and average price",
              "SELECT MIN(price), MAX(price), ROUND(AVG(price), 2) FROM order_items")
    run_query(conn, "Longest review comment (characters)",
              "SELECT MAX(LENGTH(review_comment_message)) FROM order_reviews")

    # 3. data problems, these become edge cases
    run_query(conn, "Products without a category",
              "SELECT COUNT(*) FROM products WHERE product_category_name IS NULL")
    run_query(conn, "Categories without an English translation",
              """SELECT DISTINCT p.product_category_name
                 FROM products p
                 LEFT JOIN category_translation t ON p.product_category_name = t.product_category_name
                 WHERE p.product_category_name IS NOT NULL
                   AND t.product_category_name IS NULL""")
    run_query(conn, "Orders without items",
              "SELECT COUNT(*) FROM orders WHERE order_id NOT IN (SELECT order_id FROM order_items)")
    run_query(conn, "Orders without a review",
              "SELECT COUNT(*) FROM orders WHERE order_id NOT IN (SELECT order_id FROM order_reviews)")
    run_query(conn, "Rows with a repeated review_id",
              "SELECT COUNT(*) - COUNT(DISTINCT review_id) FROM order_reviews")
    run_query(conn, "Orders with more than 1 review",
              """SELECT COUNT(*) FROM
                 (SELECT order_id FROM order_reviews GROUP BY order_id HAVING COUNT(*) > 1)""")
    run_query(conn, "Orders with more than 1 payment",
              """SELECT COUNT(*) FROM
                 (SELECT order_id FROM order_payments GROUP BY order_id HAVING COUNT(*) > 1)""")
    run_query(conn, "Delivered orders without a delivery date",
              """SELECT COUNT(*) FROM orders
                 WHERE order_status = 'delivered' AND order_delivered_customer_date IS NULL""")
    run_query(conn, "Seller city spellings that contain paulo",
              "SELECT seller_city, COUNT(*) FROM sellers WHERE seller_city LIKE '%paulo%' GROUP BY seller_city")
    run_query(conn, "Strange seller city names (with numbers or slashes)",
              "SELECT seller_city FROM sellers WHERE seller_city GLOB '*[0-9/]*'")

    # 4. proof that a wrong join gives a wrong total
    run_query(conn, "Correct total sales",
              "SELECT ROUND(SUM(price), 2) FROM order_items")
    run_query(conn, "Total sales after joining with payments (wrong, some rows count twice)",
              """SELECT ROUND(SUM(i.price), 2)
                 FROM order_items i
                 JOIN order_payments p ON i.order_id = p.order_id""")

    conn.close()

    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as file:
        file.write("\n".join(report_lines))
    print()
    print("Report saved to", REPORT_PATH)


if __name__ == "__main__":
    main()
