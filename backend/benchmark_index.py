from __future__ import annotations

import statistics
import time
from datetime import datetime

import psycopg2
from pymongo import MongoClient

POSTGRES_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "inf7225",
    "user": "admin",
    "password": "admin",
}

MONGO_URI = "mongodb://localhost:27017/"
MONGO_DB_NAME = "inf7225"

TEST_EMAIL = "user5000@example.com"
DATE_START = datetime(2025, 6, 1)
DATE_END = datetime(2025, 12, 31)

RUNS = 10


def measure_ms(fn, runs: int = RUNS) -> float:
    durations = []
    for _ in range(runs):
        start = time.perf_counter()
        fn()
        end = time.perf_counter()
        durations.append((end - start) * 1000)
    return round(statistics.mean(durations), 2)


def drop_postgres_indexes(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("DROP INDEX IF EXISTS idx_customers_email;")
        cur.execute("DROP INDEX IF EXISTS idx_orders_status_date;")
        cur.execute("DROP INDEX IF EXISTS idx_orders_status_date_category;")
    conn.commit()


def create_postgres_indexes(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("CREATE INDEX idx_customers_email ON customers(email);")
        cur.execute("CREATE INDEX idx_orders_status_date ON orders(status, order_date DESC);")
        cur.execute("CREATE INDEX idx_orders_status_date_category ON orders(status, order_date, category);")
    conn.commit()


def drop_mongo_indexes(db) -> None:
    for collection_name in ["customers", "orders"]:
        collection = db[collection_name]
        indexes = list(collection.index_information().keys())
        for idx in indexes:
            if idx != "_id_":
                collection.drop_index(idx)


def create_mongo_indexes(db) -> None:
    db.customers.create_index("email")
    db.orders.create_index([("status", 1), ("order_date", -1)])
    db.orders.create_index([("status", 1), ("order_date", 1), ("category", 1)])


def run_postgres_benchmarks(conn) -> dict[str, float]:
    results = {}

    def q1():
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name, email, city FROM customers WHERE email = %s;",
                (TEST_EMAIL,),
            )
            cur.fetchone()

    def q2():
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, customer_id, order_date, status, total
                FROM orders
                WHERE status = %s
                  AND order_date BETWEEN %s AND %s
                ORDER BY order_date DESC
                LIMIT 20;
                """,
                ("paid", DATE_START, DATE_END),
            )
            cur.fetchall()

    def q3():
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT category, COUNT(*) AS nb_orders, ROUND(SUM(total), 2) AS revenue
                FROM orders
                WHERE status = %s
                  AND order_date BETWEEN %s AND %s
                GROUP BY category
                ORDER BY revenue DESC
                LIMIT 10;
                """,
                ("paid", DATE_START, DATE_END),
            )
            cur.fetchall()

    results["Q1 simple"] = measure_ms(q1)
    results["Q2 moyenne"] = measure_ms(q2)
    results["Q3 complexe"] = measure_ms(q3)

    return results


def run_mongo_benchmarks(db) -> dict[str, float]:
    results = {}

    def q1():
        db.customers.find_one({"email": TEST_EMAIL})

    def q2():
        list(
            db.orders.find(
                {
                    "status": "paid",
                    "order_date": {"$gte": DATE_START, "$lte": DATE_END},
                }
            ).sort("order_date", -1).limit(20)
        )

    def q3():
        pipeline = [
            {
                "$match": {
                    "status": "paid",
                    "order_date": {"$gte": DATE_START, "$lte": DATE_END},
                }
            },
            {
                "$group": {
                    "_id": "$category",
                    "nb_orders": {"$sum": 1},
                    "revenue": {"$sum": "$total"},
                }
            },
            {"$sort": {"revenue": -1}},
            {"$limit": 10},
        ]
        list(db.orders.aggregate(pipeline))

    results["Q1 simple"] = measure_ms(q1)
    results["Q2 moyenne"] = measure_ms(q2)
    results["Q3 complexe"] = measure_ms(q3)

    return results


def print_results(title: str, results: dict[str, float]) -> None:
    print(f"\n{title}")
    print("-" * len(title))
    for query_name, value in results.items():
        print(f"{query_name:<15}: {value:>8} ms")


def main() -> None:
    pg_conn = psycopg2.connect(**POSTGRES_CONFIG)
    mongo_client = MongoClient(MONGO_URI)
    mongo_db = mongo_client[MONGO_DB_NAME]

    try:
        print("=== PostgreSQL : sans index ===")
        drop_postgres_indexes(pg_conn)
        pg_no_index = run_postgres_benchmarks(pg_conn)
        print_results("PostgreSQL sans index", pg_no_index)

        print("\n=== PostgreSQL : avec index ===")
        create_postgres_indexes(pg_conn)
        pg_with_index = run_postgres_benchmarks(pg_conn)
        print_results("PostgreSQL avec index", pg_with_index)

        print("\n=== MongoDB : sans index ===")
        drop_mongo_indexes(mongo_db)
        mg_no_index = run_mongo_benchmarks(mongo_db)
        print_results("MongoDB sans index", mg_no_index)

        print("\n=== MongoDB : avec index ===")
        create_mongo_indexes(mongo_db)
        mg_with_index = run_mongo_benchmarks(mongo_db)
        print_results("MongoDB avec index", mg_with_index)

    finally:
        pg_conn.close()
        mongo_client.close()


if __name__ == "__main__":
    main()