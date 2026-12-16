# Data Studies

My studies and applied projects on the path to **Data Engineering**, focused on Python, SQL, DuckDB, and end-to-end data pipelines.

## Featured Project

### [Support Tickets Medallion Pipeline](./projects/support-tickets-medallion)
An end-to-end data engineering pipeline built with **Python** and **DuckDB** using the **Medallion Architecture** (`Bronze → Silver → Gold`).

- **What it does:** Ingests dirty technical support CSVs, enforces data quality and referential integrity rules, quarantines invalid/duplicate records with explicit rejection reasons (`data/rejected/`), and outputs curated analytical tables in Gold.
- **Highlights:** Modular Python scripts, custom execution logging, multi-format date parsing, and SQL analytics via DuckDB (`COPY ... TO` exports, window functions, and data quality audits).

---

## Repository Structure

- **`projects/`** — Applied data engineering and analytics projects:
  - [`support-tickets-medallion`](./projects/support-tickets-medallion): End-to-end Bronze/Silver/Gold pipeline with Python & DuckDB *(Featured)*
  - [`net-revenue-per-marketplace`](./projects/net-revenue-per-marketplace)
  - [`csv-json-sql`](./projects/csv-json-sql)
  - [`sales-analysis`](./projects/sales-analysis)
  - [`mini-projeto-estoque`](./projects/mini-projeto-estoque)
- **`SQL/`** — SQL Server exercises, queries, and study notes.
- **`Python/`** — Python fundamentals and data manipulation studies.
