# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 8: Structured Streaming: event time, windows, watermark, late data
# MAGIC Four small batches of POS events. A 1-hour tumbling window with a 30-minute watermark,
# MAGIC output mode `append`. Before each step, **predict** what the result table will show.

# COMMAND ----------

dbutils.widgets.text("catalog", "supplychainiq")
CAT = dbutils.widgets.get("catalog")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {CAT}.ops.labs")
BASE = f"/Volumes/{CAT}/ops/labs/lab08"
OUT = f"{CAT}.ops.lab08_window_sales"
dbutils.fs.rm(BASE, True)  # start clean every time
spark.sql(f"DROP TABLE IF EXISTS {OUT}")

import json

from pyspark.sql import functions as F

BATCHES = [
    [("e1", "2015-03-01 10:05:00", 2), ("e2", "2015-03-01 10:20:00", 3)],
    [("e3", "2015-03-01 11:40:00", 1)],
    [("e4", "2015-03-01 10:30:00", 5), ("e5", "2015-03-01 11:50:00", 4)],  # e4 is LATE
    [("e6", "2015-03-01 12:45:00", 1)],
]


def run_batch(i):
    lines = "\n".join(json.dumps({"event_id": e, "event_ts": t, "units": u}) for e, t, u in BATCHES[i])
    dbutils.fs.put(f"{BASE}/in/batch{i + 1}.json", lines, True)
    q = (
        spark.readStream.schema("event_id string, event_ts timestamp, units int")
        .json(f"{BASE}/in")
        .withWatermark("event_ts", "30 minutes")
        .groupBy(F.window("event_ts", "1 hour"))
        .agg(F.sum("units").alias("units"), F.count("*").alias("events"))
        .select(F.col("window.start").alias("window_start"), "units", "events")
        .writeStream.option("checkpointLocation", f"{BASE}/chk")
        .outputMode("append")
        .trigger(availableNow=True)
        .toTable(OUT)
    )
    q.awaitTermination()
    try:
        wm = q.lastProgress["eventTime"].get("watermark")
    except Exception:  # progress format differs across runtimes; the table below is what matters
        wm = "see the query progress"
    print(f"after batch {i + 1}: watermark = {wm}")
    display(spark.table(OUT).orderBy("window_start"))

# COMMAND ----------

# MAGIC %md **Batch 1**: events at 10:05 and 10:20. Watermark = 10:20 - 30 min = 09:50.
# MAGIC Predict: will the 10:00-11:00 window appear in the table yet?

# COMMAND ----------

run_batch(0)

# COMMAND ----------

# MAGIC %md **Batch 2**: event at 11:40. Watermark moves to 11:10, which is past 11:00.
# MAGIC Predict: what appears now, with how many units?

# COMMAND ----------

run_batch(1)

# COMMAND ----------

# MAGIC %md **Batch 3**: e4 at 10:30 (LATE: its window already closed) and e5 at 11:50.
# MAGIC Predict: do the 10:00 window's units change from 5 to 10?

# COMMAND ----------

run_batch(2)

# COMMAND ----------

# MAGIC %md **Batch 4**: event at 12:45. Watermark moves to 12:15.
# MAGIC Predict: which window closes now, and with how many units (e3 + e5)?

# COMMAND ----------

run_batch(3)

# COMMAND ----------

# MAGIC %md
# MAGIC **Expected:** after batch 1 nothing; after batch 2 `10:00 | 5 | 2`; after batch 3 no
# MAGIC change (e4 was dropped as too late); after batch 4 `11:00 | 5 | 2` is added.
# MAGIC Then try: change the watermark to `"2 hours"`, run all again, and explain why e4 is now
# MAGIC counted but every window appears later. Delete the lab objects when done:

# COMMAND ----------

spark.sql(f"DROP TABLE IF EXISTS {OUT}")
dbutils.fs.rm(BASE, True)
