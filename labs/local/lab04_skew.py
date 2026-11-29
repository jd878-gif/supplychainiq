# %% [markdown]
# # Lab 4: Data skew: find it, then fix it with AQE and with salting
# One item (FOODS_3_090) gets 60% of all POS rows, like one product dominating sales.

# %%
from common import get_spark, pos_events, run
from pyspark.sql import functions as F

spark = get_spark(
    "lab04",
    spark__sql__autoBroadcastJoinThreshold="-1",  # force a shuffle join, so skew matters
    spark__sql__adaptive__enabled="false",
)
fact = pos_events(spark, hot_item_share=0.6)
# a second big-ish table keyed by item: daily prices (3,049 items x 30 days)
prices = (
    spark.range(3049 * 30)
    .select(
        F.format_string("FOODS_3_%03d", (F.col("id") % 3049).cast("int")).alias("item_id"),
        (F.col("id") / 3049).cast("int").alias("day"),
        F.round(F.rand(9) * 9 + 1, 2).alias("list_price"),
    )
    .groupBy("item_id")
    .agg(F.avg("list_price").alias("avg_list_price"))
)

# %% Step 1: see the skew in the data
fact.groupBy("item_id").count().orderBy(F.desc("count")).show(3)

# %% Step 2: join WITHOUT AQE -> one straggler task
j = fact.join(prices, "item_id")
run("skewed join, AQE off", j)
print("Stages tab -> the join stage -> Summary Metrics: Max duration >> Median = SKEW")

# %% Step 3: AQE skew join splits the hot partition
# thresholds lowered so AQE treats our small lab data as 'skewed' (defaults: 256MB, factor 5)
spark.conf.set("spark.sql.adaptive.enabled", "true")
spark.conf.set("spark.sql.adaptive.skewJoin.enabled", "true")
spark.conf.set("spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes", "1MB")
spark.conf.set("spark.sql.adaptive.advisoryPartitionSizeInBytes", "1MB")
run("skewed join, AQE skew join on", fact.join(prices, "item_id"))
print("SQL tab -> query -> SortMergeJoin node shows 'isSkew=true' / 'number of skewed partitions'")

# %% Step 4: salting (the manual fix, works on any engine)
spark.conf.set("spark.sql.adaptive.enabled", "false")
SALTS = 16
salted_fact = fact.withColumn("salt", (F.rand(13) * SALTS).cast("int"))
salted_prices = prices.crossJoin(spark.range(SALTS).select(F.col("id").cast("int").alias("salt")))
run("salted join (16 salts), AQE off", salted_fact.join(salted_prices, ["item_id", "salt"]))
print("Stages tab: the hot item is now spread over 16 tasks; Max duration is close to Median")

# %%
