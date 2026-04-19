from __future__ import annotations

import random
from datetime import datetime, timedelta

import psycopg2
from psycopg2.extras import execute_values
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

NB_CUSTOMERS = 10000
NB_ORDERS = 100000

CITIES = [
    "Montreal", "Quebec", "Laval", "Longueuil", "Sherbrooke",
    "Gatineau", "Trois-Rivieres", "Saguenay", "Brossard", "Levis"
]

STATUSES = ["paid", "pending", "cancelled", "shipped"]
CATEGORIES = ["electronics", "books", "home", "sports", "fashion"]

random.seed(42)


def random_date_2025() -> datetime:
    start = datetime(2025, 1, 1)
    end = datetime(2025, 12, 31, 23, 59, 59)
    delta = end - start
    return start + timedelta(seconds=random.randint(0, int(delta.total_seconds())))


def generate_customers(n: int) -> list[tuple]:
    customers = []
    for i in range(1, n + 1):
        name = f"Customer_{i}"
        email = f"user{i}@example.com"
        city = random.choice(CITIES)
        created_at = random_date_2025()
        customers.append((i, name, email, city, created_at))
    return customers


def generate_orders(n: int, nb_customers: int) -> list[tuple]:
    orders = []
    for i in range(1, n + 1):
        customer_id = random.randint(1, nb_customers)
        order_date = random_date_2025()
        status = random.choices(
            STATUSES,
            weights=[55, 20, 10, 15],
            k=1
        )[0]
        total = round(random.uniform(10, 2000), 2)
        category = random.choice(CATEGORIES)
        orders.append((i, customer_id, order_date, status, total, category))
    return orders


def load_postgres(customers: list[tuple], orders: list[tuple]) -> None:
    conn = psycopg2.connect(**POSTGRES_CONFIG)
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS orders;")
            cur.execute("DROP TABLE IF EXISTS customers;")

            cur.execute("""
                CREATE TABLE customers (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    city TEXT NOT NULL,
                    created_at TIMESTAMP NOT NULL
                );
            """)

            cur.execute("""
                CREATE TABLE orders (
                    id INTEGER PRIMARY KEY,
                    customer_id INTEGER NOT NULL REFERENCES customers(id),
                    order_date TIMESTAMP NOT NULL,
                    status TEXT NOT NULL,
                    total NUMERIC(10,2) NOT NULL,
                    category TEXT NOT NULL
                );
            """)

            execute_values(
                cur,
                """
                INSERT INTO customers (id, name, email, city, created_at)
                VALUES %s
                """,
                customers,
                page_size=1000,
            )

            execute_values(
                cur,
                """
                INSERT INTO orders (id, customer_id, order_date, status, total, category)
                VALUES %s
                """,
                orders,
                page_size=1000,
            )

        conn.commit()
        print("PostgreSQL: données insérées.")
    finally:
        conn.close()


def load_mongo(customers: list[tuple], orders: list[tuple]) -> None:
    client = MongoClient(MONGO_URI)
    db = client[MONGO_DB_NAME]

    db.customers.drop()
    db.orders.drop()

    customer_docs = [
        {
            "_id": c[0],
            "name": c[1],
            "email": c[2],
            "city": c[3],
            "created_at": c[4],
        }
        for c in customers
    ]

    order_docs = [
        {
            "_id": o[0],
            "customer_id": o[1],
            "order_date": o[2],
            "status": o[3],
            "total": o[4],
            "category": o[5],
        }
        for o in orders
    ]

    db.customers.insert_many(customer_docs)
    db.orders.insert_many(order_docs)

    print("MongoDB: données insérées.")
    client.close()


def main() -> None:
    print("Génération des données...")
    customers = generate_customers(NB_CUSTOMERS)
    orders = generate_orders(NB_ORDERS, NB_CUSTOMERS)

    print("Chargement dans PostgreSQL...")
    load_postgres(customers, orders)

    print("Chargement dans MongoDB...")
    load_mongo(customers, orders)

    print("Terminé.")


if __name__ == "__main__":
    main()