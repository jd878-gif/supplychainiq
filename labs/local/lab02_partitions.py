# %% [markdown]
# # Lab 2: Partitions, repartition vs coalesce, shuffle partitions, AQE coalescing

# %%
from common import get_spark, pos_events, run
from pyspark.sql import functions as F

spark = get_spark("lab02")
df = pos_events(spark)

# %% Step 1: how many partitions?
print("default parallelism:", spark.sparkContext.defaultParallelism)
print("input partitions   :", df.rdd.getNumPartitions())

# %% Step 2: repartition (full shuffle) vs coalesce (no shuffle)
r = df.repartition(4)
c = df.coalesce(4)
print("repartition(4):", r.rdd.getNumPartitions(), "| coalesce(4):", c.rdd.getNumPartitions())
r.explain()  # Exchange RoundRobinPartitioning = shuffle
c.explain()  # Coalesce, no Exchange
run("repartition(4)", r)
run("coalesce(4)", c)
print("coalesce cannot increase partitions:", df.coalesce(1000).rdd.getNumPartitions())

# %% Step 3: spark.sql.shuffle.partitions without AQE
agg = df.groupBy("item_id").agg(F.sum("units").alias("units"))
spark.conf.set("spark.sql.adaptive.enabled", "false")
for n in ["400", "8"]:
    spark.conf.set("spark.sql.shuffle.partitions", n)
    run(f"groupBy, AQE off, shuffle.partitions={n}", agg)
print("Stages tab: compare the number of tasks in the post-shuffle stage (400 vs 8)")

# %% Step 4: same with AQE on: it coalesces small shuffle partitions by itself
spark.conf.set("spark.sql.adaptive.enabled", "true")
spark.conf.set("spark.sql.shuffle.partitions", "400")
run("groupBy, AQE on, shuffle.partitions=400", agg)
print("SQL tab: open the query -> 'AQEShuffleRead coalesced' shows far fewer partitions than 400")
