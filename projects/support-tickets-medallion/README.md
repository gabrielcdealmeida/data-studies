```markdown
# Support Tickets Medallion Pipeline

A data engineering project that turns messy technical support data into clean, analysis-ready tables using the **medallion architecture** (Bronze → Silver → Gold) with Python and DuckDB.

> **Status:** Completed (v1).

## Goal

Practice the full path from raw source files to curated analytical outputs:

- Ingest raw CSV files without modifying their contents (Bronze).
- Clean, standardize, and validate records, routing invalid or duplicate rows to `data/rejected/` with a `reason` column (Silver).
- Join Silver tables and generate analytical outputs (Gold).
- Log execution steps and row counts for auditability.

## Data

The pipeline expects three CSV files in `data/raw/`:

| File | Content |
|---|---|
| `customers.csv` | Customers: `customer_id`, `name`, `city`, `email` |
| `equipment.csv` | Installed equipment: `equipment_id`, `model`, `customer_id`, `install_date` |
| `tickets.csv` | Support tickets: `ticket_id`, `equipment_id`, `opened_at`, `closed_at`, `status` |

**The data is synthetic.** It was randomly generated using an AI assistant with intentional data quality issues to simulate dirty source data and does not represent real people, companies, or equipment.

Intentional issues include inconsistent casing and spacing, misspelled city and model names, invalid or missing emails, duplicate records, mixed date/datetime formats, orphan foreign keys, missing opening dates, `closed_at` earlier than `opened_at`, closed tickets missing `closed_at`, and status values in Portuguese and English.

## Architecture

```text
data/raw  ──►  bronze  ──►  silver  ──►  gold
                              │
                              └──►  rejected (invalid/duplicate/orphan records + reason)

```

| Layer | Purpose |
| --- | --- |
| **Raw** | Source CSV files as received. |
| **Bronze** | Faithful copy of raw files (`shutil.copy2`), checking file existence, expected headers, and malformed row lengths while logging counts. |
| **Silver** | Standardized and validated tables in `data/silver/`, plus rejected/quarantined rows with `reason` in `data/rejected/`. |
| **Gold** | Analytical tables exported as CSVs in `data/gold/` using DuckDB. |

## Project structure

```text
support-tickets-medallion/
├── data/
│   ├── raw/        # dirty source files
│   ├── bronze/     # faithful copy of raw files
│   ├── silver/     # cleaned and standardized tables
│   ├── gold/       # analytical output CSVs
│   └── rejected/   # rejected rows with reason
├── src/
│   ├── bronze.py
│   ├── silver.py
│   └── gold.py
├── logs/           # execution logs (log.txt)
├── requirements.txt
└── README.md

```

## Data quality rules

Processing runs sequentially: **Bronze → Silver → Gold**, with Silver processing `customers` → `equipment` → `tickets`.

### General

* CSV files are read with `utf-8-sig`.
* Bronze does not alter data values; transformations and rejections happen in Silver.
* Rejected rows are written to `data/rejected/<table_name>.csv` with a `reason` column.

### Customers (`silver.py`)

* `name`: stripped, extra internal whitespace collapsed, and formatted with `.title()`.
* `city`: formatted with `.title()`, whitespace normalized, and mapped for known variants (`Sao Paulo` → `São Paulo`, `S.Bernardo Do Campo` / `S. Bernardo Do Campo` → `São Bernardo Do Campo`, `Maua` → `Mauá`, `Santo Andre` → `Santo André`).
* `email`: trimmed; missing values or emails without `@` or containing `@@` are cleared to `""`.
* Deduplication: rows with the same `(name, city)` are treated as duplicates; duplicate rows are sent to `data/rejected/customers.csv` with reason `Duplicate customer`.

### Equipment (`silver.py`)

* `model`: trimmed, hyphens replaced with spaces, title-cased, and mapped to canonical model names (`Micro Welder X2`, `Cast Master 5`, `GT Laser 20W`, `Print Pro 3D`, plus any already-standard names such as `Polishtech 300`).
* `install_date`: parsed across supported date and datetime formats (`%d/%m/%Y`, `%d-%b-%Y`, `%Y-%m-%d`, `%Y-%m-%d %H:%M:%S`, `%Y-%m-%d %H:%M`, `%d/%m/%Y %H:%M:%S`, `%d/%m/%Y %H:%M`) into `YYYY-MM-DD`, or `None` if unparseable.
* Foreign key check: equipment whose `customer_id` is not present in the kept `customers` rows is rejected (`Customer_ID does not exist in source` or `Customer_ID removed as a duplicate from customers.csv`).

### Tickets (`silver.py`)

* `status`: stripped, title-cased, and mapped (`Aberto` → `Open`, `Fechado` → `Closed`).
* `opened_at` and `closed_at`: parsed to `YYYY-MM-DD` or `None`.
* Duplicate `ticket_id`: first occurrence is kept for further checks; subsequent occurrences are rejected (`Duplicate Ticket ID`).
* Validation & rejection rules:
* Missing `opened_at` (`None`) → rejected (`No opening date`).
* `opened_at` later than `closed_at` → rejected (`Opened_at is later than closed_at`).
* `status == 'Closed'` with missing `closed_at` → rejected (`Status closed but no closed_at date informed`).
* `equipment_id` not found in kept `equipment` rows → rejected (`Equipment ID does not exist in the silver layer equipment.csv table`).


* Status normalization & conflict flag:
* Missing status with both dates present is set to `'Closed'`.
* If `closed_at` is present and status is `'Open'` or `'In Progress'`, status is set to `'Closed'` and `status_conflict` is set to `True` (otherwise `False`).



### Known limitations

* Deduplicating customers by `(name, city)` may treat two distinct people with the same name and city as duplicates.
* Fuzzy matching for typos/variations beyond explicit rules is out of scope.



## What I learned and highlights

- **Pipeline flow and project structure:** Gained a clear, practical understanding of how a data pipeline works end-to-end, in what sequence steps should run, why each layer exists, and how to organize folders cleanly for a data project.
- **First time using `logging` and custom exceptions:** Used Python's `logging` module for execution tracking and created a custom exception class (`ColumnsError`) for the first time.
- **File paths and copying with `pathlib` and `shutil`:** Used `Path` to resolve project paths cleanly and reference specific files/directories, and `shutil.copy2` to copy raw files into Bronze without modifying them.
- **Modularization and custom helper functions:** Made a major step forward in breaking code into functions instead of monolithic blocks, including a custom `log()` helper for distinct visual formatting (start/end banners and section dividers) and an expanded fallback-chain date parser built as a reusable function rather than an inline snippet.
- **Batch ingestion without repetition in Bronze:** Iterated over a list of input files through a shared processing block instead of repeating `with open(...)` and validation boilerplate for each file.
- **DuckDB CLI and `COPY` exports:** Went beyond basic queries by using the DuckDB CLI in the terminal to inspect data between steps, filter conditions on the fly, and validate name cleaning/deduplication (`SELECT DISTINCT`) until only the expected normalized values remained, as well as using `COPY ... TO` to materialize Gold queries directly into CSV files.



## Gold outputs (`gold.py`)

* `average_service_time_per_model.csv`: average resolution time (`closed_at - opened_at`, rounded to 2 decimals) per model for tickets with `status = 'Closed'`.
* `average_service_time_per_equipment_id.csv`: average resolution time per `equipment_id` for tickets with `status = 'Closed'`.
* `equipments_that_never_had_a_ticket.csv`: equipment records with no matching tickets.
* `recurrent_tickets.csv`: tickets where the same `equipment_id` has a new ticket opened within 0 to 30 days after the previous ticket's `closed_at`.
* `rejecteds_by_reason.csv`: count of rejected rows grouped by `reason` and source (`tickets`, `customers`, `equipments`).

## How to run

From the project root:

```bash
pip install -r requirements.txt
python src/bronze.py
python src/silver.py
python src/gold.py

```

Execution logs are appended to `logs/log.txt`.

## Tech

* Python 3 (standard library: `csv`, `pathlib`, `shutil`, `logging`, `sys`, `datetime`)
* DuckDB
* Git & GitHub