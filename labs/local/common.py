"""Shared helpers for the local Spark labs (SupplyChainIQ-shaped synthetic data)."""

import os
import sys
import time

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

# Python workers must use this same interpreter (matters on Windows for UDFs)
os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)

ROWS = int(os.environ.get("LAB_ROWS", "4000000"))  # raise or lower to fit your laptop


def get_spark(app: str, **conf: str) -> SparkSession:
    """Local Spark with the full UI at http://localhost:4040 (4041, ... if busy)."""
    active = SparkSession.getActiveSession()
    if active is not None:
        active.stop()
    b = (
        SparkSession.builder.appName(app)
        .master("local[*]")
        .config("spark.driver.memory", "4g")
        .config("spark.sql.shuffle.partitions", "64")
        .config("spark.ui.showConsoleProgress", "false")
    )
    for k, v in conf.items():
        b = b.config(k.replace("__", "."), v)
    spark = b.getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    print(f"Spark {spark.version} | cores: {spark.sparkContext.defaultParallelism}")
    print(f"Spark UI: {spark.sparkContext.uiWebUrl}")
    return spark


def pos_events(spark: SparkSession, rows: int = ROWS, hot_item_share: float = 0.0) -> DataFrame:
    """POS events shaped like bronze.pos_events: 12 stores x 3,049 items.

    hot_item_share > 0 makes one item (FOODS_3_090) take that share of all rows: data skew.
    """
    base = spark.range(rows)
    item_no = (F.rand(7) * 3049).cast("int")
    if hot_item_share > 0:
        item_no = F.when(F.rand(11) < hot_item_share, F.lit(90)).otherwise(item_no)
    return base.select(
        F.col("id").alias("event_id"),
        F.concat(
            F.element_at(
                F.array(*[F.lit(s) for s in ["CA", "TX", "WI"]]), (F.col("id") % 3 + 1).cast("int")
            ),
            F.lit("_"),
            (F.col("id") % 4 + 1).cast("string"),
        ).alias("store_id"),
        F.format_string("FOODS_3_%03d", item_no).alias("item_id"),
        (F.rand(3) * 4 + 1).cast("int").alias("units"),
        F.round(F.rand(5) * 9 + 1, 2).alias("unit_price"),
        (F.lit(1_400_000_000) + F.col("id") % 63_072_000).cast("timestamp").alias("event_ts"),
    )


def items_dim(spark: SparkSession) -> DataFrame:
    """Small dimension: 3,049 items mapped to 28 suppliers."""
    return spark.range(3049).select(
        F.format_string("FOODS_3_%03d", F.col("id").cast("int")).alias("item_id"),
        F.format_string("SUP_%02d", (F.col("id") % 28).cast("int")).alias("supplier_id"),
        F.round(F.rand(1) * 5 + 0.5, 2).alias("unit_cost"),
    )


def run(label: str, df: DataFrame) -> float:
    """Execute the whole plan without writing anything (noop sink) and time it."""
    t0 = time.perf_counter()
    df.write.format("noop").mode("overwrite").save()
    secs = time.perf_counter() - t0
    print(f"{label:<45} {secs:6.2f} s")
    return secs
