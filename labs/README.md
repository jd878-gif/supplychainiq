# Spark Hands-on Labs (SupplyChainIQ)

`Spark_Concepts_Gujarati.docx` àª¨àª¾ concepts àª¨à«‡ **àªœàª¾àª¤à«‡ àªšàª²àª¾àªµà«€àª¨à«‡** àªªàª¾àª•àª¾ àª•àª°àªµàª¾ àª®àª¾àªŸà«‡àª¨à«€ 9 labs.
Labs 1â€“7 àª¤àª®àª¾àª°àª¾ laptop àªªàª° local Spark àª®àª¾àª‚ àªšàª¾àª²à«‡ àª›à«‡, àªœà«àª¯àª¾àª‚ **àªªà«‚àª°à«àª‚ Spark UI** àª®àª³à«‡ àª›à«‡. Labs 8â€“9 Databricks àªªàª° àªšàª¾àª²à«‡ àª›à«‡.

## àªœà«€àªµàª¨àª­àª° àª¯àª¾àª¦ àª°àª¹à«‡ àª àª®àª¾àªŸà«‡àª¨à«€ àªªàª¦à«àª§àª¤àª¿: Predict â†’ Run â†’ Explain

àª¦àª°à«‡àª• step àª®àª¾àª‚:
1. **Predict (àª†àª—àª¾àª¹à«€):** àªšàª²àª¾àªµàª¤àª¾ àªªàª¹à«‡àª²àª¾ àª•àª¾àª—àª³ àªªàª° àª²àª–à«‹: "àª®àª¨à«‡ àª²àª¾àª—à«‡ àª›à«‡ àª•à«‡ ___ àª¥àª¶à«‡, àª•àª¾àª°àª£ àª•à«‡ ___".
2. **Run:** cell àªšàª²àª¾àªµà«‹, àª…àª¨à«‡ Spark UI àª®àª¾àª‚ àªœà«àª“.
3. **Explain (àª¸àª®àªœàª¾àªµà«‹):** àª†àª—àª¾àª¹à«€ àª¸àª¾àªšà«€ àªªàª¡à«€ àª•à«‡ àª–à«‹àªŸà«€? `RESULTS.md` àª®àª¾àª‚ àªªà«‹àª¤àª¾àª¨àª¾ àª¶àª¬à«àª¦à«‹àª®àª¾àª‚ 2â€“3 àª²àª¾àªˆàª¨ àª²àª–à«‹.

àª†àª—àª¾àª¹à«€ àª–à«‹àªŸà«€ àªªàª¡à«‡ àª¤à«àª¯àª¾àª°à«‡ àªœ àª®àª—àªœ àª¸à«Œàª¥à«€ àªµàª§à« àª¶à«€àª–à«‡ àª›à«‡, àªàªŸàª²à«‡ àª–à«‹àªŸà«€ àª†àª—àª¾àª¹à«€àª¥à«€ àª¡àª°àª¶à«‹ àª¨àª¹à«€àª‚. àª‰àªªàª°àª¾àª‚àª¤ 1 àª…àª àªµàª¾àª¡àª¿àª¯àª¾ àªªàª›à«€ àª…àª¨à«‡ 1 àª®àª¹àª¿àª¨àª¾ àªªàª›à«€ `RESULTS.md` àªµàª¾àª‚àªšà«€àª¨à«‡ àª¦àª°à«‡àª• lab àª®à«‹àª¢à«‡ àª¸àª®àªœàª¾àªµà«€ àªœà«àª“ (spaced repetition).

## Setup (àªàª• àªœ àªµàª¾àª°, Windows)

```powershell
winget install EclipseAdoptium.Temurin.17.JDK        # Spark àª¨à«‡ Java 17+ àªœà«‹àªˆàª
# àª¨àªµà«‹ terminal àª–à«‹àª²à«‹ (àª…àª¥àªµàª¾ VS Code restart), àªªàª›à«€:
java -version
pip install "pyspark[sql]==4.0.1"                    # pandas + pyarrow àª¸àª¾àª¥à«‡
cd labs\local
python lab01_lazy_stages.py                          # àªšàª•àª¾àª¸àª£à«€: Spark version àª…àª¨à«‡ UI link àª›àªªàª¾àªµàª¾ àªœà«‹àªˆàª
```

- VS Code àª®àª¾àª‚ `.py` file àª–à«‹àª²à«‹. àª¦àª°à«‡àª• `# %%` àª‰àªªàª° **Run Cell** àª¦à«‡àª–àª¾àª¶à«‡. Cell-by-cell àªšàª²àª¾àªµà«‹, àªœà«‡àª¥à«€ Spark UI àªšàª¾àª²à« àª°àª¹à«‡.
- Spark UI: àª›àªªàª¾àª¯à«‡àª²à«€ link (àª¸àª¾àª®àª¾àª¨à«àª¯ àª°à«€àª¤à«‡ http://localhost:4040).
- `HADOOP_HOME` / `winutils` àª¨à«€ warning àª†àªµà«‡ àª¤à«‹ àª…àªµàª—àª£à«‹. Labs disk àªªàª° àª•àª¶à«àª‚ àª²àª–àª¤àª¾ àª¨àª¥à«€ (noop sink), àªàªŸàª²à«‡ àªàª¨à«€ àªœàª°à«‚àª° àª¨àª¥à«€.
- Laptop àª§à«€àª®à«àª‚ àª²àª¾àª—à«‡ àª¤à«‹ data àª¨àª¾àª¨à«‹ àª•àª°à«‹: `$env:LAB_ROWS = "1000000"`.

## Labs

| Lab | Concepts (docx section) | Spark UI àª®àª¾àª‚ àª¶à«àª‚ àªœà«‹àªµà«àª‚ |
|---|---|---|
| 1 `lab01_lazy_stages` | Lazy evaluation, job/stage/task, narrow vs wide, shuffle (3) | Jobs tab: transformations àªªàª° job àª¨àª¥à«€; groupBy àªªàª° 2 stages |
| 2 `lab02_partitions` | Partitions, repartition vs coalesce, shuffle.partitions, AQE coalesce (6) | Post-shuffle stage àª®àª¾àª‚ tasks: 400 vs 8; AQE àª 400 àª¨à«‡ àª•à«‡àªŸàª²àª¾ àª•àª°à«àª¯àª¾ |
| 3 `lab03_joins` | Broadcast vs sort-merge, hints, semi/anti joins (7) | Plan: BroadcastHashJoin vs SortMergeJoin; fact side àª¨à«àª‚ Shuffle Write |
| 4 `lab04_skew` | Data skew, AQE skew join, salting (7.4) | Join stage â†’ Summary Metrics: Max vs Median task duration |
| 5 `lab05_cache` | cache/persist, storage levels, unpersist (8) | Storage tab: àª•à«‡àªŸàª²à«àª‚ cache àª¥àª¯à«àª‚, memory vs disk |
| 6 `lab06_udf` | Python UDF vs Pandas UDF vs built-in (10) | Plan: BatchEvalPython vs ArrowEvalPython vs Project |
| 7 `lab07_windows` | row_number dedup, lag, rowsBetween vs rangeBetween, rank (9.3, 9.4) | àªªàª°àª¿àª£àª¾àª® àª¹àª¾àª¥à«‡ àª—àª£à«€àª¨à«‡ àªšàª•àª¾àª¸à«‹ |
| 8 `databricks/lab08_streaming_watermark` | Event time, windows, watermark, late data, output modes (12) | àª¦àª°à«‡àª• batch àªªàª›à«€ table: àª•àªˆ window àª•à«àª¯àª¾àª°à«‡ àª¦à«‡àª–àª¾àª¯, àª®à«‹àª¡à«€ event àª¨à«àª‚ àª¶à«àª‚ àª¥àª¾àª¯ |
| 9 `databricks/lab09_delta_and_plans` | History, time travel, RESTORE, MERGE, CDF, OPTIMIZE, VACUUM, explain (14, 5.7) | Version àª¨àª‚àª¬àª°à«‹, operationMetrics, numFiles before/after |

Labs 8â€“9 bundle àª¸àª¾àª¥à«‡ workspace àª®àª¾àª‚ àªªàª¹à«‹àª‚àªšà«€ àªœàª¾àª¯ àª›à«‡. Workspace àª®àª¾àª‚ `.bundle/supplychainiq/prod/files/labs/databricks/` folder àª®àª¾àª‚àª¥à«€ àª–à«‹àª²à«€àª¨à«‡ àªšàª²àª¾àªµà«‹. àª àª«àª•à«àª¤ `ops.lab*` scratch objects àª¬àª¨àª¾àªµà«‡ àª›à«‡, àª…àª¨à«‡ àª…àª‚àª¤à«‡ àªàª®àª¨à«‡ àª•àª¾àª¢à«€ àª¨àª¾àª–à«‡ àª›à«‡. Pipeline tables àª«àª•à«àª¤ àªµàª‚àªšàª¾àª¯ àª›à«‡.

## Labs àªªàª›à«€àª¨àª¾ challenges (àªªà«‹àª¤àª¾àª¨à«€ àª°à«€àª¤à«‡)

1. Lab 4 àª®àª¾àª‚ `hot_item_share` 0.2, 0.6 àª…àª¨à«‡ 0.9 àª•àª°à«‹. Skew àªµàª§à«‡ àª¤à«‡àª® AQE àª¨à«‹ àª«àª¾àª¯àª¦à«‹ àª•à«‡àªŸàª²à«‹ àª¬àª¦àª²àª¾àª¯?
2. Lab 3 àª®àª¾àª‚ items dimension àª¨à«‡ 3 àª²àª¾àª– rows àª¨à«àª‚ àª¬àª¨àª¾àªµà«‹. Spark àª•à«àª¯àª¾àª°à«‡ broadcast àª›à«‹àª¡à«€àª¨à«‡ sort-merge àªªàª° àªœàª¾àª¯ àª›à«‡?
3. Lab 5 àª®àª¾àª‚ àª«àª•à«àª¤ **àªàª•** report àª°àª¾àª–à«‹. àª¹àªµà«‡ cache àª«àª¾àª¯àª¦àª¾àª•àª¾àª°àª• àª›à«‡ àª•à«‡ àª¨à«àª•àª¸àª¾àª¨àª•àª¾àª°àª•? àª•à«‡àª®?
4. Lab 8 àª®àª¾àª‚ watermark `"2 hours"` àª•àª°à«‹. àª®à«‹àª¡à«€ event àª—àª£àª¾àª¯ àª›à«‡? àªªàª°àª¿àª£àª¾àª® àª®à«‹àª¡à«àª‚ àª•à«‡àª® àª†àªµà«‡ àª›à«‡?
5. àªªà«‹àª¤àª¾àª¨à«‹ `RESULTS.md` àªœà«‹àªˆàª¨à«‡ interview àª¨à«‹ àªàª• àªœàªµàª¾àª¬ àª²àª–à«‹: *"Tell me about a time you tuned a Spark job."*
