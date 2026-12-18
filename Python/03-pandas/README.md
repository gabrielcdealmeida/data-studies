# Exploring Pandas — Equipment Cleaning & Parsing

Exploratory study script using `pandas` and `pathlib` to inspect, filter, group, normalize text values, and parse mixed date formats from `equipment.csv`.

## Structure

* `exploring_pandas.py` — Modular functions (`load_csv`, `inspect_data`, `select_columns`, `filter_rows`, `aggregate_by_group`, `clean_text_column`, `parse_date_column`) and a `__main__` execution block.
* `equipment.csv` — Sample dataset containing equipment IDs, noisy model names, customer IDs, and mixed `install_date` strings.

## How to Run

```bash
python exploring_pandas.py

```

## Notes from This Study

* `clean_text_column` copies the DataFrame, applies `.str.strip().str.title()`, and maps remaining variants via `.replace(corrections)`.
* `parse_date_column` converts mixed date strings with `pd.to_datetime(..., format="mixed", dayfirst=True, errors="coerce")`, storing internal `datetime64` values (rendered as `YYYY-MM-DD` on print).
* In `__main__`, `clean_df` and `parsed_dates_df` are currently derived independently from `df_equipment` rather than chained in sequence.