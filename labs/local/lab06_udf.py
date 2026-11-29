# %% [markdown]
# # Lab 6: built-in function vs Pandas UDF vs Python UDF
# Same result three ways: revenue in another currency, rounded.

# %%
import pandas as pd
from common import get_spark, pos_events, run
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType

spark = get_spark("lab06")
# cache the input so we time ONLY the function, not the data generation
df = (
    pos_events(spark, rows=2_000_000)
    .withColumn("revenue", F.col("units") * F.col("unit_price"))
    .select("revenue")
    .cache()
)
df.count()


@F.udf(DoubleType())
def to_cad_py(x):
    return round(x * 1.36, 2)


@F.pandas_udf(DoubleType())
def to_cad_pandas(x: pd.Series) -> pd.Series:
    return (x * 1.36).round(2)


# %% Step 1: the three ways (each run twice; the faster run counts, the first one warms up)
ways = {
    "built-in F.round(col * 1.36)": df.select(F.round(F.col("revenue") * 1.36, 2)),
    "Pandas UDF (Arrow batches)": df.select(to_cad_pandas("revenue")),
    "Python UDF (row by row)": df.select(to_cad_py("revenue")),
}
best = {name: min(run(name, q) for _ in range(2)) for name, q in ways.items()}
b = best["built-in F.round(col * 1.36)"]
for name, secs in best.items():
    print(f"{name:<32} best {secs:5.2f} s = {secs / b:4.1f}x built-in")

# %% Step 2: why: look at the plans
ways["Python UDF (row by row)"].explain()  # BatchEvalPython: rows serialised to Python
ways["Pandas UDF (Arrow batches)"].explain()  # ArrowEvalPython: Arrow batches
ways["built-in F.round(col * 1.36)"].explain()  # plain Project, stays in the JVM
df.unpersist()

# %%
