# My lab results

My own numbers from my laptop runs. Reread this file before an interview.
Laptop: 12 cores, Windows, Spark 4.3.0 (local[*]), LAB_ROWS = 4,000,000 (Lab 6: 2,000,000; Lab 7: 5 hand-made rows)

| Lab | What I predicted | What happened (numbers) | Why |
|---|---|---|---|
| 1 Lazy / stages | groupBy = 1 job with 2 stages; 64 tasks after the shuffle | Building the plan ran **0 jobs**. Narrow ops: 1 job, 1 stage, 12 tasks. groupBy ran as **2 jobs**: 12 tasks, then **1 task** (12 skipped). Every repeat action re-ran all 12 tasks | Transformations are lazy. AQE runs each query stage as its own job and coalesced 64 shuffle partitions into 1, because `partial_sum` before the shuffle left only ~12 rows per partition. "Skipped" = stage output reused. No cache = full recompute on every action |
| 2 Partitions | More partitions = more parallelism = faster | 400 vs 8 shuffle partitions (AQE off): **3 s vs 0.7 s** (412 vs 20 tasks). **AQE turned 400 into 1** (0.7 s + 0.09 s). `repartition(4)`: 2 stages (shuffle). `coalesce(4)`: 1 stage, 4 tasks. `coalesce(1000)` stayed at 12 | Only 3,049 groups: 400 tiny tasks pay task overhead for almost no work. AQE coalesces small shuffle partitions. `coalesce` merges partitions without a shuffle and cannot increase them. Gotcha: with AQE, `getNumPartitions()` on a shuffled plan triggered a job |
| 3 Joins | Broadcast faster than sort-merge | **Broadcast: 1 stage, 12 tasks, 2 s** (+1 s to build the broadcast). **Sort-merge: 3 stages, 88 tasks, 7 s**. `broadcast()` hint won even with threshold = -1. Semi/anti joins afterwards: 4 stages, 89 tasks | Broadcast ships the 3,049-row dimension to every executor, so the 4M-row fact table never moves. Sort-merge shuffles and sorts both sides. The session config (broadcast off) silently made the later semi/anti joins shuffle joins too |
| 4 Skew | One straggler task with AQE off; AQE and salting both fix it | One item = **60% of rows** (1.2M of 2M in my check). **AQE off: 3 stages, 88 tasks, 11 s.** AQE skew join: map stages 9 s + **join stage 2 s, 32 tasks**. **First salting run: 856 tasks, 27 s**. Fixed salting (broadcast salts): ___ s. Max vs median task (Stages tab): ___ s vs ___ s | AQE split the hot partition and coalesced the small ones (64 → 32 tasks). Total job time hid the gain: data generation and shuffle cost the same in both runs, so compare the join stage. My salting `crossJoin` ran with broadcast disabled, so it became a **CartesianProduct**: 64 × 12 = 768 extra tasks. Broadcasting the 16 salts fixed it (BroadcastNestedLoopJoin) |
| 5 Cache | Cache makes the 3 reports much faster | Each cached report was **2–4x faster** (5.5 → 1.2 s, 3.4 → 0.9 s, 2.8 → 1.9 s). Totals: **~11.7 s without cache vs ~11 s with** (incl. **~7 s to fill** the cache). Cached size: ___ MB (Storage tab) | Filling the cache computes the whole join once more and stores every column. With only 3 reuses it barely broke even. Uncached runs went 4 → 3 → 2 s on the same data: JVM warm-up, so never time the first run |
| 6 UDFs | Python UDF much slower than Pandas UDF; both slower than built-in | Built-in **0.31 s**; **Pandas UDF 64x, Python UDF 65x** the built-in (~20 s each). Both plans showed **ArrowEvalPython** (types 101 and 200). Python UDF with Arrow off: ___ s (BatchEvalPython) | Built-ins run inside the JVM with codegen; UDFs ship data to Python processes. Spark 4.x runs plain `@udf` Arrow-optimized too, so the two UDFs cost the same here. On Windows each task starts a new Python worker (no fork daemon) and re-imports pandas/pyarrow. On Linux the same test was 1.5x (Pandas) and 4.4x (Python) |
| 7 Windows | rowsBetween and rangeBetween give the same moving sum | Dedup: **5 → 4 rows**. On 2015-01-04 (01-03 missing): **sum_rows = 60, sum_range = 40**. rank 1,1,3 vs dense_rank 1,1,2 vs row_number 1,2,3. Each tiny job still took **~18–20 s** | `rowsBetween(-1, 0)` = previous ROW (01-02); `rangeBetween(-1, 0)` = previous DAY by value (01-03, empty). For date windows with gaps, use range. My guess for the 18 s: `createDataFrame(list)` needs Python workers to unpickle rows, the same Windows worker cost as Lab 6 (not measured) |
| 8 Watermark | e4 (10:30, arrives after the 10:00 window closed) is dropped | late event e4: counted / dropped (to do on Databricks) | |
| 9 Delta | | files before/after OPTIMIZE: ___ / ___ (to do on Databricks) | |

## Top 5 lessons
1. **Shuffle is the main cost.** Broadcast joins, partial aggregation and `coalesce` all avoid or shrink it.
2. **AQE changes the plan at run time:** it coalesces partitions, splits skew and runs queries as several jobs.
3. **Job time can mislead.** Compare stage-level metrics (max vs median task), not only the total.
4. **Measure "best practices".** More partitions and caching only help in the right conditions.
5. **Read the physical plan.** It exposed a CartesianProduct, Arrow UDFs and whether broadcast really happened.

## One interview story from these labs
**Situation:** I wanted to see Spark's performance trade-offs myself instead of only reading about them, so I ran experiments on a local 12-core Spark 4.3 with SupplyChainIQ-shaped POS data (4M rows), including a skew test where one item had 60% of all rows.

**What I measured:** In the Spark UI the skewed sort-merge join took 11 s for 88 tasks. With AQE skew join on, the join stage itself finished in 2 s, because AQE split the hot partition. Salting is the manual fix, so I tried that next, and it was much slower: 856 tasks and 27 s.

**What I changed:** The physical plan showed why. My salt `crossJoin` had become a CartesianProduct, because broadcast was disabled for the session, and that multiplied the partitions to 64 × 12. I broadcast the 16-row salt table, which turned it into a BroadcastNestedLoopJoin.

**Result:** Two lessons. Compare stage metrics rather than total job time, and check the physical plan after any crossJoin. The same habit caught two other surprises in my other tests: in Spark 4.x even plain Python UDFs run Arrow-optimized, and built-in functions were 64x faster than either UDF.

## Interview one-liners
- "A broadcast join took 2 s and 12 tasks; sort-merge took 7 s and 88 tasks on the same 4M rows."
- "With AQE off, 400 shuffle partitions were 4x slower than 8; with AQE on, Spark coalesced the 400 into 1."
- "Caching three reports barely broke even: each report got 2–4x faster, but filling the cache cost 7 s."
- "Built-in functions were 64x faster than UDFs; in Spark 4.x plain Python UDFs also use Arrow."
- "rowsBetween counts rows and rangeBetween counts values; with a missing day they gave 60 vs 40."
