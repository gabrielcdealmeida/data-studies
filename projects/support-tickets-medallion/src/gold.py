import duckdb
from pathlib import Path
import logging

## Sets logging
logging.basicConfig(
    filename=Path(__file__).resolve().parent.parent / 'logs' / 'log.txt',
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s',
    datefmt="%Y-%m-%d %H:%M:%S"
)

## Logging function
def log(level, string):
    if level == 'info':
        logging.info(string)

    elif level == 'info_div':
        logging.info("-" * 60)
        logging.info(string)

    elif level == 'warning':
        logging.warning(string)

    elif level == 'error':
        logging.info("-" * 60) 
        logging.error(string)

    elif level == 'init':
        logging.info("=" * 60) 
        logging.info(string)
        logging.info("=" * 60)

    elif level == 'end':
        logging.info("-" * 60) 
        logging.info(string)
        logging.info(("=" * 60) + '\n')

## Checks if files exist
def check_files(file):
    if file.exists() == True:
        pass
    else:
        log('error', f'Error: File {file} not found!')
        log('error', 'GOLD PIPELINE - EXECUTION INTERRUPTED')
        raise FileNotFoundError(f'File {file} not found.')

## Finds out the table's size using the table name
def table_size(table):
    total_rows = duckdb.sql(f'''
    SELECT COUNT(*) FROM "{table}"
''').fetchall()[0][0]
    return total_rows

## Finds out the table's size using the query
def query_table_size(query):
    total_rows = duckdb.sql(f'''
    SELECT COUNT(*) 
    FROM ({query}) AS result
''').fetchall()[0][0]
    return total_rows

## Sets the file path
file_root = Path(__file__).resolve().parent.parent
file_path_silver = file_root / 'data' / 'silver'
file_path_gold = file_root / 'data' / 'gold'
file_path_rejected = file_root / 'data' / 'rejected'

customers_file = file_path_silver / 'customers.csv'
equipment_file = file_path_silver / 'equipment.csv'
tickets_file = file_path_silver / 'tickets.csv'

rej_customers_file = file_path_rejected / 'customers.csv'
rej_equipment_file = file_path_rejected / 'equipment.csv'
rej_tickets_file = file_path_rejected / 'tickets.csv'

log('init', 'GOLD PIPELINE - EXECUTION STARTED')
check_files(customers_file)
check_files(equipment_file)
check_files(tickets_file)

## Joins the three tables from the silver layer
query_1 = f'''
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
    '''

## Average service time per model (Only with closed tickets)
query_2 = ''' 
    SELECT
        model,
        ROUND(AVG(closed_at - opened_at), 2) AS days
    FROM support_tickets_table
    WHERE status = 'Closed'
    GROUP BY model
    ORDER BY days DESC
'''

## Average service time per equipment_id (Only with closed tickets) 
query_3 = '''
    SELECT
        equipment_id,
        ROUND(AVG(closed_at - opened_at), 2) AS days
    FROM support_tickets_table
    WHERE status = 'Closed'
    GROUP BY equipment_id
    ORDER BY days DESC
'''

## Equipments that never had a ticket
query_4 = f'''
    SELECT  DISTINCT
        t.ticket_id,
        e.equipment_id,
        e.model,
    FROM "{equipment_file}" as e
    LEFT JOIN "{tickets_file}" as t
    ON e.equipment_id = t.equipment_id
    WHERE t.equipment_id IS NULL
'''

## Recurrent tickets: Same equipment with a new ticket within 30 days
query_5 = '''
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
'''

## Counts the rejected lines from each table with the reason
query_6 = f'''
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
'''

duckdb.sql(query_1)
log('info_div', 'Customers, Equipments and Tickets tables joined successfully...')
log('info', f'{table_size("support_tickets_table")} rows in total')

## Checks how many closed rows were there - by status
total_closed_rows = duckdb.sql('''
    SELECT COUNT(*)
    FROM support_tickets_table
    WHERE status = 'Closed'
''').fetchall()[0][0]

## Checks how many closed rows were there - by closed at NOT NULL
total_closed_rows_by_date = duckdb.sql('''
    SELECT COUNT(*)
    FROM support_tickets_table
    WHERE closed_at IS NOT NULL
''').fetchall()[0][0]

log('info', f'{total_closed_rows} rows with "Closed" status used for the analysis - by status')
log('info', f'{total_closed_rows_by_date} rows with "Closed" status used for the analysis - by closed_at NOT NULL')

if total_closed_rows != total_closed_rows_by_date:
    log('warning', f'Closed ticket count mismatch: {total_closed_rows} by status, {total_closed_rows_by_date} by closed_at. Check tickets with closed_at filled but status not "Closed".')
else:
    log('info', f'Closed ticket count matching. Difference: {total_closed_rows_by_date - total_closed_rows}')
duckdb.sql(query_2).show()
duckdb.sql(f'''
    COPY ({query_2})
    TO '{file_path_gold}/average_service_time_per_model.csv'
    (HEADER, DELIMITER ',', OVERWRITE_OR_IGNORE)
''')
log('info_div', 'Average service time per model: file created successfully...')
log('info', f'{query_table_size(query_2)} rows in total')

duckdb.sql(query_3).show()
duckdb.sql(f'''
    COPY ({query_3})
    TO '{file_path_gold}/average_service_time_per_equipment_id.csv'
    (HEADER, DELIMITER ',', OVERWRITE_OR_IGNORE)
''')
log('info_div', 'Average service time per equipment_id: file created successfully...')
log('info', f'{query_table_size(query_3)} rows in total')

duckdb.sql(query_4).show()
duckdb.sql(f'''
    COPY ({query_4})
    TO '{file_path_gold}/equipments_that_never_had_a_ticket.csv'
    (HEADER, DELIMITER ',', OVERWRITE_OR_IGNORE)
''')
log('info_div', 'Equipments that never had a ticket: file created successfully...')
log('info', f'{query_table_size(query_4)} rows in total')

duckdb.sql(query_5).show()
duckdb.sql(f'''
    COPY ({query_5})
    TO '{file_path_gold}/recurrent_tickets.csv'
    (HEADER, DELIMITER ',', OVERWRITE_OR_IGNORE)
''')
log('info_div', 'Recurrent tickets: file created successfully...')
log('info', f'{query_table_size(query_5)} rows in total')

duckdb.sql(query_6).show()
duckdb.sql(f'''
    COPY ({query_6})
    TO '{file_path_gold}/rejecteds_by_reason.csv'
    (HEADER, DELIMITER ',', OVERWRITE_OR_IGNORE)
''')
log('info_div', 'Rejected records by reason: file created successfully...')
log('info', f'{query_table_size(query_6)} different reasons in total')

log('end', 'GOLD PIPELINE - EXECUTION COMPLETED')