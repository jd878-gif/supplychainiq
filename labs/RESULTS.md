# My lab results

Fill this in as you go: your own numbers + your own words. Before an interview, reread this file.
Laptop: ___ cores, ___ GB RAM, LAB_ROWS = ___

| Lab | What I predicted | What happened (numbers) | Why (my words) |
|---|---|---|---|
| 1 Lazy / stages | | | |
| 2 Partitions | | 400 vs 8 shuffle partitions: ___ s vs ___ s; AQE turned 400 into ___ | |
| 3 Joins | | broadcast ___ s vs sort-merge ___ s | |
| 4 Skew | | max vs median task: ___ s vs ___ s; AQE ___ s; salting ___ s | |
| 5 Cache | | 3 reports: ___ s without, ___ s with (incl. fill) | |
| 6 UDFs | | Python UDF ___x, Pandas UDF ___x the built-in | |
| 7 Windows | | | |
| 8 Watermark | | late event e4: counted / dropped | |
| 9 Delta | | files before/after OPTIMIZE: ___ / ___ | |

## One interview story from these labs
Situation:
What I measured:
What I changed:
Result:
