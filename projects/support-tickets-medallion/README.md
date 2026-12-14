# Support Tickets Medallion Pipeline

A small data engineering project that turns messy technical support data into clean, analysis-ready tables, using the **medallion architecture** (bronze → silver → gold) with Python and DuckDB.

> **Status:** work in progress. See [Project status](#project-status).

## Goal

Practice the full path from dirty source files to trusted data:

- Ingest raw CSV files without changing them (bronze).
- Clean, standardize and validate them, sending invalid records to a rejected area with the reason (silver).
- Join the clean tables and deliver answers to business questions (gold).
- Log every step, so each run can be audited.

## Data

The input is three CSV files in `data/raw/`:

| File | Content |
|---|---|
| `customers.csv` | Customers: id, name, city, email |
| `equipment.csv` | Installed equipment: id, model, customer, install date |
| `tickets.csv` | Support tickets: id, equipment, opened/closed dates, status |

**The data is synthetic.** It was generated with an AI assistant, with intentional errors, to simulate dirty source data. It does not contain real people or companies.

Intentional problems include inconsistent name and city spelling, invalid emails, duplicated customers, model names written in several ways, dates in mixed formats, orphan foreign keys, repeated ticket ids, empty fields, closing dates before opening dates and status values in two languages.

## Architecture

```
data/raw  ──►  bronze  ──►  silver  ──►  gold
                              │
                              └──►  rejected (invalid records + reason)
```

| Layer | Purpose |
|---|---|
| **Raw** | Source files, exactly as received. |
| **Bronze** | Faithful copy of the raw files. Nothing is corrected. Checks that files exist, required columns are present and rows are well formed, and logs the row counts. |
| **Silver** | Cleaned and standardized tables. Records that break a rule are written to `data/rejected/` with a `reason` column instead of being silently dropped. |
| **Gold** | Final tables that answer business questions. |

## Project structure

```
support-tickets-medallion/
├── data/
│   ├── raw/        # dirty source files
│   ├── bronze/     # faithful copy of raw
│   ├── silver/     # cleaned and standardized
│   ├── gold/       # final analytical tables
│   └── rejected/   # invalid records, with reason
├── src/
│   ├── bronze.py
│   ├── silver.py
│   └── gold.py
├── logs/           # execution logs
├── requirements.txt
└── README.md
```

## Data quality rules

Processing order: customers → equipment → tickets, so referential integrity cascades from parent to child tables.

### General

- Raw files are read as UTF-8 with BOM (`utf-8-sig`).
- Bronze keeps the data exactly as received. All fixes happen in silver.
- Invalid records are never silently dropped: they go to `data/rejected/` with a `reason` column.

### customers

- Names: trim, collapse repeated spaces, standardize capitalization.
- City: normalize case, accents and abbreviations to one canonical name (e.g. "Maua", "MAUÁ" → "Mauá"; "S.Bernardo do Campo" → "São Bernardo do Campo").
- Invalid or missing email: the customer is kept and the email is set to empty (it is not needed for the analysis).
- Duplicate customer = same normalized name **and** same normalized city. The record with a valid email is kept (tie-break: lowest `customer_id`); the others are rejected. The same name in different cities is **not** a duplicate.

### equipment

- Model: normalize spelling and map every variant to the 5 canonical models (Cast Master 5, Print Pro 3D, Polishtech 300, Micro Welder X2, GT Laser 20W).
- Install date: parse the two known formats (`YYYY-MM-DD` and `DD/MM/YYYY`) and output ISO dates. A missing date is kept as empty.
- Missing `customer_id`, or one that is not in the clean customers table: rejected.

### tickets

- Duplicate `ticket_id`: keep the first occurrence in file order and reject the rest. The repeated ids belong to different tickets, so this is a documented trade-off.
- Missing `equipment_id`, or one that is not in the clean equipment table: rejected.
- Missing or unparseable `opened_at`: rejected.
- `closed_at` earlier than `opened_at`: rejected.
- Status: map all variants to 3 values: `open`, `in_progress`, `closed` (Aberto/Open → `open`, Fechado/Closed → `closed`).
- `closed_at` is the source of truth for "closed". If the raw status disagrees with a valid `closed_at`, the ticket is kept and flagged as a status conflict instead of being rejected.
- Status says closed but `closed_at` is empty: rejected.


### Known limitations

- Customers with the same name and city are treated as duplicates, which may merge two different people.
- Fuzzy matching of similar names or emails is out of scope.

## Gold tables (planned)

- Average resolution time per equipment and per model (closed tickets only).
- Equipment with no tickets.
- Recurring tickets: same equipment with a new ticket opened within 30 days of the closing of the previous one.
- Rejected records count per reason, per table.

## How to run

From the project root:

```bash
pip install -r requirements.txt

python src/bronze.py
python src/silver.py
python src/gold.py
```

Run the commands from the project root, because file paths are relative to it. Each run appends to the log files in `logs/`.

## Project status

| Step | Status |
|---|---|
| Bronze: copy, file/column/row checks, logging | Done |
| Silver: customers | Done |
| Silver: equipment | Done |
| Silver: tickets | Done |
| Gold tables | Done |
| Data quality report (rows in, kept and rejected per table) | To do |

## Tech

Python (standard library `csv` and `logging`), DuckDB for exploration and analysis, Git.
