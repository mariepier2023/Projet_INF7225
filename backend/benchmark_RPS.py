from __future__ import annotations

import concurrent.futures
import random
import statistics
import threading
import time
from dataclasses import dataclass
from typing import Callable, List

import psycopg2
import psycopg2.pool
from pymongo import MongoClient

# ----------------------------
# CONFIGURATION
# ----------------------------
PG_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "inf7225",
    "user": "admin",
    "password": "admin",
}

MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "inf7225"

TARGET_RPS_VALUES = [100, 200, 500, 700, 750, 800, 1000, 2000]
TEST_DURATION_SECONDS = 15
MAX_WORKERS = 64

PRODUCT_NAMES = [f"product_{i}" for i in range(1, 100001)]
CATEGORIES = ["hair", "skin", "body", "makeup", "health"]

random.seed(42)

# ----------------------------
# CONNECTION POOL POSTGRES
# ----------------------------
pg_pool = psycopg2.pool.SimpleConnectionPool(1, 20, **PG_CONFIG)


@dataclass
class Result:
    latencies_ms: List[float]
    errors: int
    completed: int
    elapsed_s: float


# ----------------------------
# POSTGRES BENCH
# ----------------------------
class PostgresBench:
    def __init__(self) -> None:
        self.local = threading.local()

    def conn(self):
        if not hasattr(self.local, "conn"):
            self.local.conn = pg_pool.getconn()
        return self.local.conn

    def point_lookup(self) -> None:
        name = random.choice(PRODUCT_NAMES)
        with self.conn().cursor() as cur:
            cur.execute(
                "SELECT id, name, price, stock FROM product WHERE name = %s;",
                (name,),
            )
            cur.fetchone()

    def range_query(self) -> None:
        category = random.choice(CATEGORIES)
        max_price = round(random.uniform(10, 100), 2)
        with self.conn().cursor() as cur:
            cur.execute(
                """
                SELECT id, name, category, price
                FROM product
                WHERE category = %s AND price < %s
                ORDER BY price ASC
                LIMIT 20;
                """,
                (category, max_price),
            )
            cur.fetchall()

    def insert_test(self):
        name = f"product_test_{random.randint(1, 1_000_000)}"
        with self.conn().cursor() as cur:
            cur.execute(
                "INSERT INTO product (name, category, price, stock) VALUES (%s, %s, %s, %s)",
                (name, "test", 10.0, 5),
            )
        self.conn().commit()

    def update_test(self):
        name = random.choice(PRODUCT_NAMES)
        with self.conn().cursor() as cur:
            cur.execute(
                "UPDATE product SET price = price + 1 WHERE name = %s;",
                (name,),
            )
        self.conn().commit()

    def delete_test(self):
        with self.conn().cursor() as cur:
            cur.execute("""
                DELETE FROM product
                WHERE id IN (
                    SELECT id FROM product
                    WHERE category = 'test'
                    LIMIT 1
                );
            """)
        self.conn().commit()
# ----------------------------
# MONGO BENCH
# ----------------------------
class MongoBench:
    def __init__(self) -> None:
        self.local = threading.local()

    def db(self):
        if not hasattr(self.local, "client"):
            self.local.client = MongoClient(
                MONGO_URI,
                maxPoolSize=50,
                serverSelectionTimeoutMS=5000,
            )
            self.local.db = self.local.client[DB_NAME]
        return self.local.db

    def point_lookup(self) -> None:
        name = random.choice(PRODUCT_NAMES)
        self.db().product.find_one({"name": name})

    def range_query(self) -> None:
        category = random.choice(CATEGORIES)
        max_price = round(random.uniform(10, 100), 2)
        list(
            self.db().product.find(
                {"category": category, "price": {"$lt": max_price}}
            ).sort("price", 1).limit(20)
        )

    def insert_test(self):
        self.db().product.insert_one({
            "name": f"product_test_{random.randint(1, 1_000_000)}",
            "category": "test",
            "price": 10.0,
            "stock": 5
        })

    def update_test(self):
        name = random.choice(PRODUCT_NAMES)
        self.db().product.update_one(
            {"name": name},
            {"$inc": {"price": 1}}
        )

    def delete_test(self):
        self.db().product.delete_one({"category": "test"})

# ----------------------------
# METRICS
# ----------------------------
def percentile(values: List[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = int((len(ordered) - 1) * p)
    return ordered[k]


# ----------------------------
# LOAD TEST ENGINE
# ----------------------------
def run_load_test(
    operation: Callable[[], None],
    target_rps: int,
    duration_s: int,
    max_workers: int,
) -> Result:
    latencies: List[float] = []
    errors = 0
    completed = 0
    lock = threading.Lock()

    start = time.perf_counter()
    end = start + duration_s

    def one_call():
        nonlocal errors, completed
        t0 = time.perf_counter()
        try:
            operation()
            latency_ms = (time.perf_counter() - t0) * 1000
            with lock:
                latencies.append(latency_ms)
                completed += 1
        except Exception:
            with lock:
                errors += 1

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = []
        next_fire = start
        interval = 1.0 / target_rps

        while True:
            now = time.perf_counter()
            if now >= end:
                break

            if now >= next_fire:
                futures.append(executor.submit(one_call))
                next_fire += interval
            else:
                time.sleep(min(0.001, next_fire - now))

        for f in futures:
            f.result()

    elapsed = time.perf_counter() - start

    return Result(
        latencies_ms=latencies,
        errors=errors,
        completed=completed,
        elapsed_s=elapsed,
    )


# ----------------------------
# PRINT RESULTS
# ----------------------------
def print_summary(db_name: str, test_name: str, target_rps: int, result: Result) -> None:
    avg_ms = statistics.mean(result.latencies_ms) if result.latencies_ms else 0.0
    p95_ms = percentile(result.latencies_ms, 0.95)
    actual_rps = result.completed / result.elapsed_s if result.elapsed_s > 0 else 0.0

    print(
        f"{db_name:<10} | {test_name:<12} | cible={target_rps:>4} RPS "
        f"| réel={actual_rps:>7.2f} RPS | avg={avg_ms:>7.2f} ms "
        f"| p95={p95_ms:>7.2f} ms | erreurs={result.errors}"
    )


# ----------------------------
# MAIN
# ----------------------------
def main() -> None:
    pg = PostgresBench()
    mg = MongoBench()

    tests = [
        ("point_lookup", lambda db: db.point_lookup()),
        ("range_query", lambda db: db.range_query()),
        ("insert", lambda db: db.insert_test()),
        ("update", lambda db: db.update_test()),
        ("delete", lambda db: db.delete_test()),
    ]

    print("\n🚀 Début des tests RPS\n")

    for target_rps in TARGET_RPS_VALUES:
        print(f"\n=== RPS cible: {target_rps} ===")

        for test_name, test_fn in tests:
            pg_result = run_load_test(
                operation=lambda: test_fn(pg),
                target_rps=target_rps,
                duration_s=TEST_DURATION_SECONDS,
                max_workers=MAX_WORKERS,
            )
            print_summary("PostgreSQL", test_name, target_rps, pg_result)

            mg_result = run_load_test(
                operation=lambda: test_fn(mg),
                target_rps=target_rps,
                duration_s=TEST_DURATION_SECONDS,
                max_workers=MAX_WORKERS,
            )
            print_summary("MongoDB", test_name, target_rps, mg_result)


if __name__ == "__main__":
    main()