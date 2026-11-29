# SupplyChainIQ

Production-style lakehouse on **Azure Databricks** that answers: *which suppliers cause stockouts, and how much revenue do we lose?*

Real Walmart demand (M5) drives a simulated supply chain (suppliers, purchase orders, shipments, inventory)
with **injected faults and a ground-truth table**, so every data-quality rule and estimate is graded, not assumed.

## Results so far
| Area | Result (graded against ground truth) |
|---|---|
| Bronze ingestion (Auto Loader) | Incremental + exactly-once; schema drift (`carrier_code`) evolved automatically |
| POS deduplication | 14,765 / 14,765 injected duplicates removed, 0 remaining |
| Inventory DQ | 31 / 31 bad rows quarantined, 0 false alarms |
| Completeness monitor | 7 / 7 late files caught; holidays separated; 1 real Walmart store anomaly surfaced |
| Postgres CDC (query-based) + SCD2 | Silver POs = source (1,059,859); received POs = shipment files exactly |
| Supplier scorecard | Unreliable suppliers found blind: OTIF 0.31 vs 0.91; 3x lost-sales rate |
| Lost-sales estimate (censored demand) | EM estimator captures ~70% of true loss (WAPE 0.30); reported as a lower bound |
| Demand forecast (LightGBM + MLflow) | 28-day direct forecast on censoring-corrected demand, graded vs true demand: item-day WAPE 0.845 vs 0.834 for a 28-day moving average, so the champion/challenger gate did **not** promote it (see ADR 0002) |
| Kimball star schema (Gold) | 4 conformed dimensions (product as SCD2) + periodic-snapshot inventory fact + accumulating-snapshot PO fact; key, SCD2, referential-integrity and reconciliation tests; answers the 5 [business questions](docs/business_questions.md): 17.9M fact rows reconcile exactly, OTIF vs stockout correlation -0.669 |
| Lakeflow Declarative Pipeline | Shipments (1.4M rows), product SCD2 and supplier KPIs re-implemented declaratively: DQ rules as expectations + quarantine, SCD2 via AUTO CDC, materialized views; first run green, output in `<catalog>.lakeflow` |

## Dashboard (Databricks AI/BI)
![Executive](docs/images/dashboard_executive.png)
![Suppliers](docs/images/dashboard_suppliers.png)
![Data quality](docs/images/dashboard_dq.png)

## Architecture
```mermaid
flowchart LR
  subgraph Sources
    GEN["Generator<br/>(M5 demand + simulated supply,<br/>injected faults, ground truth)"]
    PG[("Postgres<br/>products, suppliers, POs")]
  end
  subgraph ADLS["ADLS Gen2 (Unity Catalog)"]
    LAND["landing volume<br/>POS JSON, shipments + inventory CSV"]
  end
  subgraph Lakehouse["Azure Databricks, serverless"]
    BR["Bronze<br/>Auto Loader, schema evolution"]
    BRC["Bronze CDC"]
    SI["Silver<br/>dedup, quarantine, DQ, SCD2"]
    GO["Gold<br/>item-day fact, store KPIs,<br/>lost sales, supplier scorecard"]
    OPS["ops<br/>dq_results, completeness,<br/>ground truth"]
  end
  GEN -->|azcopy| LAND --> BR --> SI --> GO
  PG -->|Lakehouse Federation,<br/>watermark CDC| BRC --> SI
  SI --> OPS
  GO --> DASH["AI/BI dashboard"]
  GO --> VAL["Validation vs ground truth"]
```

**Orchestration:** a daily Lakeflow Job (`supplychainiq_daily`, 11 tasks, serverless) and a weekly training job
(`supplychainiq_forecast_weekly`). The daily job has retries, timeouts, failure email
and data-quality assertions that fail the run (`ops.dq_results`).
A Lakeflow Declarative Pipeline (`supplychainiq_declarative`) shows the same shipment/SCD2/KPI logic declared instead
of hand-coded: expectations, quarantine, AUTO CDC and materialized views, written to `<catalog>.lakeflow`.
**Deployment:** the job is defined as code in a Databricks Asset Bundle (`databricks.yml`, `resources/`) with `dev` and
`prod` targets; GitHub Actions lints, tests and validates every push and deploys to prod from `main`.

## Dimensional model (Gold star schema)
```mermaid
erDiagram
  dim_date ||--o{ fct_inventory_daily : date_key
  dim_store ||--o{ fct_inventory_daily : store_key
  dim_product ||--o{ fct_inventory_daily : product_key
  dim_supplier ||--o{ fct_inventory_daily : supplier_key
  dim_date ||--o{ fct_po_delivery : "4 date roles"
  dim_store ||--o{ fct_po_delivery : store_key
  dim_product ||--o{ fct_po_delivery : product_key
  dim_supplier ||--o{ fct_po_delivery : supplier_key
  fct_inventory_daily {
    int date_key
    bigint store_key
    bigint product_key
    bigint supplier_key
    int on_hand "semi-additive"
    int units_sold "additive"
    double revenue "additive"
    double est_lost_units "additive"
  }
  fct_po_delivery {
    string po_id "degenerate dimension"
    int order_date_key
    int expected_date_key
    int arrival_date_key
    int qty_ordered
    int qty_shipped
    int days_late
    int is_otif
  }
  dim_product {
    bigint product_key
    string item_id
    string supplier_id
    date effective_from
    date effective_to
    boolean is_current
  }
```

**Bus matrix** (business process x conformed dimension):

| Business process | Fact (type) | Grain | Date | Store | Product | Supplier |
|---|---|---|---|---|---|---|
| Inventory and sales | `fct_inventory_daily` (periodic snapshot) | store x item x day | âœ“ | âœ“ | âœ“ (as of day) | âœ“ (as of day) |
| Purchasing and delivery | `fct_po_delivery` (accumulating snapshot) | one purchase order | âœ“ x4 roles | âœ“ | âœ“ (as of order date) | âœ“ |

Why it exists and what it answers: [ADR 0006](docs/adr/0006-kimball-star-schema.md),
[business questions](docs/business_questions.md).

## Roadmap
- [x] Generator, fault injection, ground truth (local, tested, CI)
- [x] Azure + Unity Catalog setup; Bronze; Silver + DQ; Gold; Postgres CDC + SCD2
- [x] Lakeflow Job orchestration + alerts
- [x] AI/BI dashboard
- [x] Lakeflow Declarative Pipeline (expectations, quarantine, AUTO CDC SCD2, materialized views)
- [x] Asset Bundles + CI/CD (dev/prod)
- [x] Demand forecast + MLflow (champion/challenger gate in Unity Catalog)
- [x] Kimball star schema on Gold (conformed dimensions, SCD2, periodic + accumulating snapshot facts, model tests)

## Design decisions
| ADR | Decision |
|---|---|
| [0001](docs/adr/0001-azure-databricks.md) | Azure Databricks, serverless only, Unity Catalog |
| [0002](docs/adr/0002-one-model-rule-based-stockout.md) | One demand forecast; stockout risk as a rule on it |
| [0003](docs/adr/0003-generator-assumptions.md) | Real demand + simulated supply, graded against ground truth |
| [0004](docs/adr/0004-query-based-cdc.md) | Query-based watermark CDC via Lakehouse Federation |
| [0005](docs/adr/0005-censored-demand-lower-bound.md) | Lost sales from censored demand, reported as a lower bound |
| [0006](docs/adr/0006-kimball-star-schema.md) | Kimball star schema as the consumption layer on top of Gold |

## Repo layout
- `src/supplychainiq/generator/`: simulation + fault injection (tested)
- `notebooks/databricks/`: Bronze, Silver, Gold, CDC, forecast (`50_forecast_train`) and validation notebooks (`_common` holds shared config + DQ helpers)
- `pipelines/`: Lakeflow Declarative Pipeline (`supplychainiq_declarative.py`)
- `databricks.yml`, `resources/`: Asset Bundle (daily job, weekly forecast job, declarative pipeline, dev/prod targets)
- `.github/workflows/ci.yml`: lint, tests, bundle validate, deploy to prod on `main`
- `scripts/`: data download, landing upload, Postgres replay
- `docs/`: ADRs, tuning log, data profile, dashboard screenshots

## Local setup
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
bash scripts/download_data.sh
pytest -q && ruff check .
```

## Deploy
```bash
databricks auth login --host <workspace-url>
databricks bundle validate -t prod
databricks bundle deploy -t prod
databricks bundle run -t prod supplychainiq_daily
```
`-t dev` deploys a per-user copy (`[dev <user>]` prefix, schedule paused) against the `supplychainiq_dev` catalog.
CI does the prod deploy automatically on every push to `main` (secrets: `DATABRICKS_HOST`, `DATABRICKS_TOKEN`).
