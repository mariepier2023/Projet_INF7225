from __future__ import annotations

import random
from typing import List, Tuple

import psycopg2
from psycopg2.extras import execute_values
from pymongo import MongoClient

PG_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "inf7225",
    "user": "admin",
    "password": "admin",
}

# Mongo SANS auth (important)
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "inf7225"

NB_PRODUCTS = 1_000_000
CATEGORIES = ["hair", "skin", "body", "makeup", "health"]

random.seed(42)


# ----------------------------
# DATA GENERATION
# ----------------------------
def generate_products(n: int) -> List[Tuple]:
    rows = []
    for i in range(1, n + 1):
        name = f"product_{i}"
        category = random.choice(CATEGORIES)
        price = round(random.uniform(1, 150), 2)
        stock = random.randint(0, 1000)
        rows.append((name, category, price, stock))
    return rows


# ----------------------------
# POSTGRESQL
# ----------------------------
def seed_postgres(rows: List[Tuple]) -> None:
    conn = psycopg2.connect(**PG_CONFIG)
    try:
        with conn.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS product;")

            cur.execute("""
                CREATE TABLE product (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    price NUMERIC(10,2) NOT NULL,
                    stock INTEGER NOT NULL
                );
            """)

            # ⚡ optimisation insert
            cur.execute("SET synchronous_commit TO OFF;")

            execute_values(
                cur,
                """
                INSERT INTO product (name, category, price, stock)
                VALUES %s
                """,
                rows,
                page_size=5000,
            )

            # Index
            cur.execute("CREATE INDEX idx_product_name ON product(name);")
            cur.execute("CREATE INDEX idx_product_price ON product(price);")
            cur.execute("CREATE INDEX idx_product_category_price ON product(category, price);")

        conn.commit()
        print("✅ PostgreSQL seed terminé.")

    finally:
        conn.close()


# ----------------------------
# MONGODB
# ----------------------------
def seed_mongo(rows: List[Tuple]) -> None:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = client[DB_NAME]

    try:
        db.product.drop()

        docs = [
            {
                "name": r[0],
                "category": r[1],
                "price": r[2],
                "stock": r[3],
            }
            for r in rows
        ]

        batch_size = 5000

        for i in range(0, len(docs), batch_size):
            batch = docs[i:i + batch_size]
            db.product.insert_many(batch, ordered=False)  # ⚡ plus rapide

        # Index
        db.product.create_index("name")
        db.product.create_index("price")
        db.product.create_index([("category", 1), ("price", 1)])

        print("✅ MongoDB seed terminé.")

    finally:
        client.close()


# ----------------------------
# MAIN
# ----------------------------
def main() -> None:
    print("📦 Génération des données...")
    rows = generate_products(NB_PRODUCTS)

    print("📥 Insertion PostgreSQL...")
    seed_postgres(rows)

    print("📥 Insertion MongoDB...")
    seed_mongo(rows)

    print("🚀 Seed complet !")


if __name__ == "__main__":
    main()