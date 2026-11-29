# %% [markdown]
# # Lab 3: Join strategies: broadcast hash join vs sort-merge join

# %%
from common import get_spark, items_dim, pos_events, run
from pyspark.sql import functions as F

spark = get_spark("lab03", spark__sql__adaptive__enabled="false")  # see the planner's own choice
fact, items = pos_events(spark), items_dim(spark)

# %% Step 1: default: the small side (3,049 rows) is under 10 MB -> broadcast
j = fact.join(items, "item_id")
j.explain()  # BroadcastHashJoin, BroadcastExchange; the fact side has NO Exchange
run("default (broadcast)", j)

# %% Step 2: switch broadcast off -> sort-merge join (both sides shuffled + sorted)
spark.conf.set("spark.sql.autoBroadcastJoinThreshold", "-1")
j2 = fact.join(items, "item_id")
j2.explain()  # SortMergeJoin, Exchange on BOTH sides, Sort
run("sort-merge join (broadcast disabled)", j2)

# %% Step 3: a hint wins even with the threshold off
j3 = fact.join(F.broadcast(items), "item_id")
j3.explain()
run("broadcast() hint", j3)
print("Stages tab: sort-merge shows a large 'Shuffle Write' for the fact side; broadcast does not")

# %% Step 4: semi and anti joins (no columns from the right side)
sold_items = fact.select("item_id").distinct()
print("items never sold (left_anti):", items.join(sold_items, "item_id", "left_anti").count())
print("items sold      (left_semi):", items.join(sold_items, "item_id", "left_semi").count())

# %%
