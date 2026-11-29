# %% [markdown]
# # Lab 7: Window functions: dedup, lag, and rowsBetween vs rangeBetween
# Small hand-made data, so you can check every number yourself.

# %%
from common import get_spark
from pyspark.sql import Window
from pyspark.sql import functions as F

spark = get_spark("lab07")
rows = [  # store CA_1, item A; 2015-01-03 is MISSING (like a quarantined row)
    ("e1", "CA_1", "A", "2015-01-01", 10, "f1"),
    ("e2", "CA_1", "A", "2015-01-02", 20, "f1"),
    ("e2", "CA_1", "A", "2015-01-02", 20, "f2"),  # duplicate of e2 from a re-sent file
    ("e4", "CA_1", "A", "2015-01-04", 40, "f2"),
    ("e5", "CA_1", "A", "2015-01-05", 50, "f3"),
]
df = spark.createDataFrame(
    rows, "event_id string, store_id string, item_id string, d string, units int, file string"
)
df = df.withColumn("d", F.to_date("d"))

# %% Step 1: dedup: keep the first copy of each event_id (row_number)
w = Window.partitionBy("event_id").orderBy("file")
dedup = df.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn")
print("before:", df.count(), "| after dedup:", dedup.count())

# %% Step 2: lag: change vs the previous ROW
w_item = Window.partitionBy("store_id", "item_id").orderBy("d")
dedup.withColumn("prev_units", F.lag("units").over(w_item)).show()

# %% Step 3: 2-day moving sum: rows vs range
day = F.datediff("d", F.lit("2015-01-01"))
by_rows = w_item.rowsBetween(-1, 0)  # this row + previous ROW
by_range = (
    Window.partitionBy("store_id", "item_id").orderBy(day).rangeBetween(-1, 0)
)  # previous DAY
dedup.select(
    "d",
    "units",
    F.sum("units").over(by_rows).alias("sum_rows"),
    F.sum("units").over(by_range).alias("sum_range"),
).show()
print("2015-01-04: sum_rows = 60 (adds 01-02 because it is the previous ROW),")
print("            sum_range = 40 (01-03 is missing, so there is nothing in the previous DAY)")

# %% Step 4: rank vs dense_rank vs row_number with ties
t = spark.createDataFrame([("x", 5), ("y", 5), ("z", 3)], "item string, units int")
wr = Window.orderBy(F.desc("units"))
t.select(
    "item",
    "units",
    F.row_number().over(wr).alias("row_number"),
    F.rank().over(wr).alias("rank"),
    F.dense_rank().over(wr).alias("dense_rank"),
).show()

# %%
