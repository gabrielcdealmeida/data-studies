import duckdb
from pathlib import Path

## Sets the file path
file_root = Path(__file__).resolve().parent.parent
file_path_silver = file_root / 'data' / 'silver'
file_path_rejected = file_root / 'data' / 'rejected'

customers_file = file_path_silver / 'customers.csv'
equipment_file = file_path_silver / 'equipment.csv'
tickets_file = file_path_silver / 'tickets.csv'

rej_customers_file = file_path_rejected / 'customers.csv'
rej_equipment_file = file_path_rejected / 'equipment.csv'
rej_tickets_file = file_path_rejected / 'tickets.csv'

 
## Joins the three tables from the silver layer
duckdb.sql(f'''
    CREATE OR REPLACE VIEW support_tickets_table AS
        SELECT 
            t.ticket_id,
            t.equipment_id,
            e.model,
            c.customer_id,
            c.name,
            t.opened_at,
            t.closed_at,
            t.status,
            t.status_conflict
        FROM "{tickets_file}" AS t
        LEFT JOIN "{equipment_file}" AS e
        ON t.equipment_id = e.equipment_id
        LEFT JOIN "{customers_file}" AS c
        ON e.customer_id = c.customer_id
''')

## Average service time per model (Only with closed tickets)
duckdb.sql(''' 
    SELECT
        model,
        ROUND(AVG(closed_at - opened_at), 2) AS days
    FROM support_tickets_table
    WHERE status = 'Closed'
    GROUP BY model
    ORDER BY days DESC
''').show()

## Average service time per equipment_id (Only with closed tickets) 
duckdb.sql('''
    SELECT
        equipment_id,
        ROUND(AVG(closed_at - opened_at), 2) AS days
    FROM support_tickets_table
    WHERE status = 'Closed'
    GROUP BY equipment_id
    ORDER BY days DESC
''').show()

## Equipments that never had a ticket
duckdb.sql(f'''
    SELECT  DISTINCT
        t.ticket_id,
        e.equipment_id,
        e.model,
    FROM "{equipment_file}" as e
    LEFT JOIN "{tickets_file}" as t
    ON e.equipment_id = t.equipment_id
    WHERE t.equipment_id IS NULL
''').show()

## Recurrent tickets: Same equipment with a new ticket within 30 days
duckdb.sql('''
    WITH
    tickets_history AS (
        SELECT
        *,
        LAG(closed_at) OVER (
            PARTITION BY equipment_id
            ORDER BY opened_at
        ) AS previous_closed_at
        FROM support_tickets_table
    ),

    recurrence_analysis AS (
        SELECT 
        *,
        DATE_DIFF(
            'day',
            previous_closed_at,
            opened_at
        ) AS days_between_tickets
        FROM tickets_history
    )

    SELECT
        ticket_id,
        equipment_id,
        model,
        name,
        previous_closed_at,
        opened_at,
        days_between_tickets
    FROM recurrence_analysis
    WHERE days_between_tickets BETWEEN 0 AND 30
    ORDER BY previous_closed_at ASC
''').show()

## Counts the rejected lines from each table with the reason
duckdb.sql(f'''
    SELECT
        reason,
        source,
        COUNT(*) AS total_rejected
    FROM (
        SELECT reason, 'tickets' AS source
        FROM "{rej_tickets_file}"

        UNION ALL

        SELECT reason, 'customers' AS source
        FROM "{rej_customers_file}"

        UNION ALL

        SELECT reason, 'equipments' AS source
        FROM "{rej_equipment_file}"
    )
    GROUP BY reason, source
    ORDER BY total_rejected DESC
''').show()
