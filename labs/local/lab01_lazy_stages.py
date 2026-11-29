# %% [markdown]
# # Lab 1: Lazy evaluation, jobs, stages, tasks, narrow vs wide
# Open the Spark UI link printed below in a browser and keep it open.

# %%
import time

from common import get_spark, pos_events, run
from pyspark.sql import functions as F

spark = get_spark("lab01")

# %% Step 1: transformations are lazy (nothing runs)
t0 = time.perf_counter()
df = pos_events(spark)
narrow = df.filter(F.col("units") > 1).withColumn("revenue", F.col("units") * F.col("unit_price"))
print(f"built the plan in {time.perf_counter() - t0:.3f} s (no job yet: check the Jobs tab)")

# %% Step 2: an action starts a job. Narrow only -> 1 stage
run("narrow only (filter + withColumn)", narrow)
print("Jobs tab: open the newest job -> 1 stage, no Exchange")

# %% Step 3: a wide transformation adds a shuffle -> a new stage
wide = narrow.groupBy("store_id").agg(F.sum("revenue").alias("revenue"))
wide.explain("formatted")  # look for 'Exchange hashpartitioning(store_id ...)' = shuffle
run("wide (groupBy store_id)", wide)
print("Jobs tab: newest job -> 2 stages; Stages tab: shuffle write / shuffle read columns")

# %% Step 4: every action is a separate job and re-runs the whole plan
for i in range(2):
    run(f"same plan, action #{i + 1}", wide)
print("Same plan ran twice from scratch (lazy + no cache). Lab 5 fixes this with cache().")

# %% Step 5: tasks = partitions
print("input partitions:", df.rdd.getNumPartitions())
print("Stages tab: tasks in stage 1 = input partitions; after the shuffle = shuffle partitions")

# %%
