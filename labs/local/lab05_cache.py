# %% [markdown]
# # Lab 5: cache() / persist(): when it helps, and what it costs

# %%
from common import get_spark, items_dim, pos_events, run
from pyspark import StorageLevel
from pyspark.sql import functions as F

spark = get_spark("lab05")
# an 'expensive' base: join + derived columns, reused by three reports
base = (
    pos_events(spark)
    .join(items_dim(spark), "item_id")
    .withColumn("revenue", F.col("units") * F.col("unit_price"))
    .withColumn("margin", F.col("revenue") - F.col("units") * F.col("unit_cost"))
)
reports = {
    "by store": base.groupBy("store_id").agg(F.sum("revenue")),
    "by supplier": base.groupBy("supplier_id").agg(F.sum("margin")),
    "by item": base.groupBy("item_id").agg(F.sum("units")),
}

# %% Step 1: three reports WITHOUT cache: the join runs three times
no_cache = sum(run(f"no cache: {k}", df) for k, df in reports.items())

# %% Step 2: cache the base, fill it once, then the same three reports
base.persist(StorageLevel.MEMORY_AND_DISK)
fill = run("fill the cache (first action)", base)
with_cache = sum(run(f"cached: {k}", df) for k, df in reports.items())
print(f"total without cache: {no_cache:.2f} s | with cache: {fill + with_cache:.2f} s (incl. fill)")
print("Storage tab: the cached DataFrame, fraction cached, size in memory / on disk")
base.explain()  # InMemoryRelation / InMemoryTableScan

# %% Step 3: always release it
base.unpersist()
print("Storage tab is empty again. Cache only what is reused AND fits; it competes with joins.")

# %%
