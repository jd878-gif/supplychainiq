# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 9: Delta Lake features + query plans on the real SupplyChainIQ tables
# MAGIC Works on a scratch copy (`ops.lab09_shipments`); your pipeline tables are only read.

# COMMAND ----------

dbutils.widgets.text("catalog", "supplychainiq")
CAT = dbutils.widgets.get("catalog")
T = f"{CAT}.ops.lab09_shipments"
spark.sql(f"""CREATE OR REPLACE TABLE {T} AS
              SELECT shipment_id, po_id, arrival_date, qty_shipped
              FROM {CAT}.silver.shipments LIMIT 50000""")
display(spark.sql(f"DESCRIBE HISTORY {T}"))  # version 0: CREATE OR REPLACE TABLE AS SELECT

# COMMAND ----------

# MAGIC %md ## Part A: every write is a new version (transaction log)

# COMMAND ----------

spark.sql(f"UPDATE {T} SET qty_shipped = qty_shipped * 2 WHERE qty_shipped < 5")
spark.sql(f"DELETE FROM {T} WHERE qty_shipped = 0")
display(
    spark.sql(f"DESCRIBE HISTORY {T}").select("version", "operation", "operationMetrics")
)  # look at numUpdatedRows / numDeletedRows

# COMMAND ----------

# MAGIC %md ## Part B: time travel and RESTORE

# COMMAND ----------

v0 = spark.sql(f"SELECT COUNT(*) AS n FROM {T} VERSION AS OF 0").first().n
now = spark.table(T).count()
print(f"version 0: {v0} rows | now: {now} rows | deleted: {v0 - now}")
display(spark.sql(f"SELECT * FROM {T} VERSION AS OF 0 EXCEPT SELECT * FROM {T}").limit(10))

spark.sql(f"RESTORE TABLE {T} TO VERSION AS OF 0")
print("after RESTORE:", spark.table(T).count(), "rows (RESTORE itself is a new version)")

# COMMAND ----------

# MAGIC %md ## Part C: MERGE (upsert) and Change Data Feed

# COMMAND ----------

spark.sql(f"ALTER TABLE {T} SET TBLPROPERTIES (delta.enableChangeDataFeed = true)")
start = spark.sql(f"DESCRIBE HISTORY {T}").agg({"version": "max"}).first()[0] + 1
spark.sql(f"""
MERGE INTO {T} t
USING (SELECT shipment_id, po_id, arrival_date, qty_shipped + 100 AS qty_shipped
       FROM {T} LIMIT 3
       UNION ALL
       SELECT 'SHP_LAB_NEW', 'PO_LAB', DATE'2016-01-01', 7) s
ON t.shipment_id = s.shipment_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *""")
display(
    spark.sql(f"SELECT _change_type, shipment_id, qty_shipped FROM table_changes('{T}', {start})")
)  # update_preimage / update_postimage for 3 rows, insert for 1

# COMMAND ----------

# MAGIC %md ## Part D: small files, OPTIMIZE, VACUUM

# COMMAND ----------

before = spark.sql(f"DESCRIBE DETAIL {T}").select("numFiles", "sizeInBytes").first()
spark.sql(f"OPTIMIZE {T}")
after = spark.sql(f"DESCRIBE DETAIL {T}").select("numFiles", "sizeInBytes").first()
print(f"files before OPTIMIZE: {before.numFiles} | after: {after.numFiles}")
display(spark.sql(f"VACUUM {T} DRY RUN"))  # files older than retention that VACUUM would delete

# COMMAND ----------

# MAGIC %md ## Part E: read real query plans (join strategy, pushed filters)

# COMMAND ----------

fact = spark.table(f"{CAT}.gold.fact_item_day")
item_avg = fact.groupBy("item_id").agg({"units_sold": "avg"})
fact.join(item_avg, "item_id").explain("formatted")
# Questions: BroadcastHashJoin or SortMergeJoin? Why? Where are the Exchange (shuffle) nodes?
fact.where("snapshot_date = DATE'2015-06-01' AND store_id = 'CA_1'").explain("formatted")
# Question: which filters appear under PushedFilters / data filters (file skipping)?

# COMMAND ----------

spark.sql(f"DROP TABLE IF EXISTS {T}")  # clean up
