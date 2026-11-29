# ADR 0006: Kimball star schema as the consumption layer on top of Gold

- Status: Accepted
- Date: 2026-11-28

## Context
The medallion layers were built for pipeline correctness (dedup, CDC, data quality). When the business
questions were written down (`docs/business_questions.md`), the wide Gold tables could not answer three of
them consistently:
- **Supplier attribution over time.** 215 product changes include supplier switches. On `gold.fact_item_day`
  every analyst had to write their own SCD2 as-of join, so the same question could get different answers.
- **Cross-process questions.** Deliveries (one row per PO) and inventory (one row per store-item-day) had no
  shared, governed keys, so "do late deliveries cause stockouts?" needed ad-hoc joins.
- **Measure semantics.** Nothing marked `on_hand` as semi-additive, so a dashboard could sum it over a month
  and report ~30x the real inventory.

## Decision
Add a Kimball star schema in the Gold schema (notebook `32_gold_star_schema`, a task in the daily job):
- **Conformed dimensions:** `dim_date` (role-playing, with SNAP and events), `dim_store`, `dim_supplier`
  (SCD Type 1), `dim_product` (**SCD Type 2**, `effective_from` inclusive / `effective_to` exclusive,
  version 1 effective from 1900-01-01).
- **Facts:** `fct_inventory_daily`, a periodic snapshot at store x item x day, and `fct_po_delivery`,
  an accumulating snapshot with one row per purchase order and four date roles.
- **Keys:** surrogate keys are `xxhash64` of the natural key (+ version date). They are deterministic, so a
  full rebuild gives the same keys and no key map table is needed. `date_key` is a readable yyyymmdd integer.
  `-1` is the unknown member, so a fact never drops a row because of a missing dimension value.
- **As-of resolution at load time:** product and supplier keys are looked up for the event date once.
  Consumers only write equality joins.
- **Tests** (hard, written to `ops.dq_results`): key uniqueness, one current version per item, contiguous
  SCD2 ranges, fact grain uniqueness, referential integrity for every foreign key, unknown-member usage, and
  reconciliation to `fact_item_day` (rows, units, revenue, lost units) and to the supplier scorecard
  (on-time rate per supplier).

## Alternatives considered
- **Keep only the wide Gold tables:** simplest, but it leaves history logic to every consumer.
- **Snowflake schema** (product â†’ department â†’ category tables): normalises the dimensions but adds joins;
  columnar storage already compresses the repeated values, so star wins for BI.
- **Identity columns or a key-map table for surrogate keys:** stable, but needs incremental key management.
  Hash keys give the same stability for full rebuilds at this size; a collision would fail the uniqueness test.
- **dbt:** a good fit for this layer, but the project already runs SQL in Databricks notebooks under one job and
  one bundle; adding a second tool was not worth it here.

## Consequences
- Business questions become simple star joins with one consistent answer (see `docs/business_questions.md`).
- The supplier stays out of SCD2 history (Type 1); if supplier attributes ever need history, it becomes Type 2.
- The layer is a full rebuild after Gold (minutes at this size). At larger scale, the facts would be
  incremental MERGEs keyed on their grain.
