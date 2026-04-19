from pymongo import MongoClient
import psycopg2
import random

PG_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "inf7225",
    "user": "admin",
    "password": "admin",
}

MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "inf7225"

NB_PRODUCTS = 200000

def generate_data():
    data = []
    for i in range(NB_PRODUCTS):
        data.append((
            f"product_{i}",
            random.choice(["hair", "skin", "body"]),
            round(random.uniform(1, 100), 2),
            random.randint(0, 1000)
        ))
    return data

from psycopg2.extras import execute_values

def seed_postgres(data):
    conn = psycopg2.connect(**PG_CONFIG)
    cur = conn.cursor()

    print("SQL - Création table...")
    cur.execute("DROP TABLE IF EXISTS product;")
    cur.execute("""
        CREATE TABLE product (
            id SERIAL PRIMARY KEY,
            name TEXT,
            category TEXT,
            price FLOAT,
            stock INT
        );
    """)

    print("Insertion PostgreSQL (batch)...")

    execute_values(
        cur,
        "INSERT INTO product (name, category, price, stock) VALUES %s",
        data,
        page_size=5000
    )

    conn.commit()
    conn.close()

    print("PostgreSQL terminé ✅")

def seed_mongo(data):
    print("MongoDB - Insertion...")
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    db.product.drop()

    docs = [
        {"name": d[0], "category": d[1], "price": d[2], "stock": d[3]}
        for d in data
    ]

    db.product.insert_many(docs)

    client.close()
    print("MongoDB terminé ✅")

data = generate_data()
seed_postgres(data)
seed_mongo(data)

print("Seed terminé")