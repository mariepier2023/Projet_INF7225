from pyspark.sql import SparkSession
from pyspark.sql.functions import col
import time
import os

os.environ["HADOOP_HOME"] = "C:\\hadoop"
os.environ["PATH"] += ";C:\\hadoop\\bin"

spark = SparkSession.builder \
    .master("local[*]") \
    .appName("SQL vs Mongo Spark") \
    .config("spark.jars.packages",
            "org.mongodb.spark:mongo-spark-connector_2.12:10.4.0,org.postgresql:postgresql:42.7.3") \
    .config("spark.mongodb.read.connection.uri", "mongodb://localhost:27017/inf7225.product") \
    .getOrCreate()

# ----------------------------
# TEST POSTGRESQL
# ----------------------------
def test_postgres(partitions):
    print(f"\nPostgreSQL - Partitions: {partitions}")

    df = spark.read \
        .format("jdbc") \
        .option("url", "jdbc:postgresql://localhost:5432/inf7225") \
        .option("dbtable", "product") \
        .option("user", "admin") \
        .option("password", "admin") \
        .option("driver", "org.postgresql.Driver") \
        .load()

    df = df.repartition(partitions)

    start = time.time()

    result = df.filter(col("price") < 50) \
               .groupBy("category") \
               .count()

    result.collect()

    end = time.time()

    print(f"Temps: {end - start:.2f} sec")


# ----------------------------
# TEST MONGODB
# ----------------------------
def test_mongo(partitions):
    print(f"\nMongoDB - Partitions: {partitions}")

    df = spark.read.format("mongodb").load()

    df = df.repartition(partitions)

    start = time.time()

    result = df.filter(col("price") < 50) \
               .groupBy("category") \
               .count()

    result.collect()

    end = time.time()

    print(f"Temps: {end - start:.2f} sec")


# ----------------------------
# SCALABILITY TEST
# ----------------------------
for p in [1, 2, 4, 8, 16]:
    test_postgres(p)
    test_mongo(p)