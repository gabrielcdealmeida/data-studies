import csv
from pathlib import Path
import logging
import sys
from datetime import datetime as dt

## Sets the filepath
file_root = Path(__file__).resolve().parent.parent
file_path = file_root / 'data' / 'bronze'
file_path_silver = file_root / 'data' / 'silver'
file_path_rejected = file_root / 'data' / 'rejected'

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
        logging.info('\n')
        logging.info("=" * 60) 
        logging.info(string)
        logging.info("=" * 60)

    elif level == 'end':
        logging.info("-" * 60) 
        logging.info(string)
        logging.info("=" * 60)

def correct_date(row, column_position):
    ## EXAMPLE: 01/02/2001 > 2001-02-01
    try:
        parsed_date = dt.strptime(row[column_position], '%d/%m/%Y')
        row[column_position] = parsed_date.strftime('%Y-%m-%d')
        return row[column_position]
    except ValueError:
        pass

    ## EXAMPLE: 01-Feb-2001 > 2001-02-01
    try:
        parsed_date = dt.strptime(row[column_position], '%d-%b-%Y')
        row[column_position] = parsed_date.strftime('%Y-%m-%d')
        return row[column_position]    
    except ValueError:
        pass

    ## EXAMPLE: 2001-02-01 (str) > 2001-02-01 (date)
    try:
        parsed_date = dt.strptime(row[column_position], '%Y-%m-%d')
        row[column_position] = parsed_date.strftime('%Y-%m-%d')
        return row[column_position]
    except ValueError:
        pass

    ## EXAMPLE: 2001-02-01 00:00:00 > 2001-02-01
    try:
        parsed_date = dt.strptime(row[column_position], '%Y-%m-%d %H:%M:%S')
        row[column_position] = parsed_date.strftime('%Y-%m-%d')
        return row[column_position]
    except ValueError:
        pass

    ## EXAMPLE: 2001-02-01 00:00 > 2001-02-01
    try:
        parsed_date = dt.strptime(row[column_position], '%Y-%m-%d %H:%M')
        row[column_position] = parsed_date.strftime('%Y-%m-%d')
        return row[column_position]
    except ValueError:
        pass

    ## EXAMPLE: 01/02/2001 00:00:00 > 2001-02-01
    try:
        parsed_date = dt.strptime(row[column_position], '%d/%m/%Y %H:%M:%S')
        row[column_position] = parsed_date.strftime('%Y-%m-%d')
        return row[column_position]
    except ValueError:
        pass

    ## EXAMPLE: 01/02/2001 00:00 > 2001-02-01
    try:
        parsed_date = dt.strptime(row[column_position], '%d/%m/%Y %H:%M')
        row[column_position] = parsed_date.strftime('%Y-%m-%d')
        return row[column_position]
    except ValueError:
        pass

    row[column_position] = None   
    return row[column_position]

## Reads the CSV file
def read_csv(filename):
    table = []
    header = []

    try:
        with open(file_path / filename, mode='r', encoding='utf-8-sig', newline='') as file:
                log('info_div', f'Checking {filename}...')
                data = csv.reader(file)
                header = next(data)

                for row in data:
                    table.append(row)

                return header, table
        
    except FileNotFoundError as e:
        print(f'Error: File {filename} not found!')
        log('error', f'Error: File {filename} not found!')
        log('error', 'SILVER PIPELINE - EXECUTION INTERRUPTED')
        return e

## Cleans the customers file
def clean_customers(table):
    clean_rows = []
    invalid_email_ids = []

    count_empty_email = 0
    count_invalid_email = 0

    for row in table:
        
        ## Cleans empty spaces and formats the name of the customer
        row[1] = row[1].strip().title()

        ## Formats the name of the cities
        row[2] = row[2].title()
        row[2] = ' '.join(row[2].split())

        ## São Paulo
        if row[2] == 'Sao Paulo':
            row[2] = 'São Paulo'

        ## São Bernardo do Campo
        if row[2] == 'S.Bernardo Do Campo' or row[2] == 'S. Bernardo Do Campo':
            row[2] = 'São Bernardo Do Campo'

        ## Mauá
        if row[2] == 'Maua':
            row[2] = 'Mauá'

        ## Santo André
        if row[2] == 'Santo Andre':
            row[2] = 'Santo André'

        ## Formats the email addresses and makes the invalid ones empty
        row[3] = row[3].strip()
        
        if row[3] == '':
            count_empty_email += 1

        if '@' not in row[3] or '@@' in row[3]:
            count_invalid_email += 1
            row[3] = ''

            invalid_email_ids.append(row[0])

        ## Adds the clean rows to a list
        clean_rows.append(row)

    log('info', f'{count_invalid_email} invalid emails set to empty ({count_empty_email} already empty). IDs: {", ".join(invalid_email_ids)}.')
    log('info', 'customers.csv: Name, City and Email cleaned successfully!')

    return clean_rows

## Looks for duplicate customers, stores the rejected rows and final rows
def deduplicate_customers(table):
    rejected_rows = []
    final_rows = []
    seen = set()
    rej_count = 0

    ## Sorts the list leaving empty email addressess at last
    clean_rows = table
    clean_rows = sorted(clean_rows, key=lambda row: row[3] == '')

    for c_row in clean_rows:
        ## Compares the name and city, the two requirements to determine duplicity
        key = (c_row[1], c_row[2])

        if key not in seen:
            seen.add(key)
        else:
            ## Counts how many duplicates were there
            rej_count += 1
            log('warning', f'Rejected duplicate: ID {c_row[0]}, {c_row[1]}')
            rejected_rows.append(c_row + ['Duplicate customer'])

    ## Generates the final list
    rejected_ids = {row[0] for row in rejected_rows}
    clean_rows = sorted(clean_rows, key=lambda row: int(row[0]), reverse=False)

    for f_row in clean_rows:
        if f_row[0] not in rejected_ids:
            final_rows.append(f_row)

    return final_rows, rejected_rows, rej_count, len(clean_rows), list(rejected_ids)

## Writes the final file and the rejecteds file - customers
def write_file_customers(filename, header, rejected_list, final_list, rej_count, clean_rows):
    ## Writes the duplicates on the rejected customers file
    try:
        with open(file_path_rejected / filename, mode='w', encoding='utf-8-sig', newline='' ) as rejecteds_file:
            writer_rej = csv.writer(rejecteds_file)
            header_rej = header + ['reason']
            writer_rej.writerow(header_rej)
            writer_rej.writerows(rejected_list)

    except FileNotFoundError as e:
        print(f'Error: File path to {filename} not found!')
        log('error', f'Error: File path to {filename} not found!')
        log('error', 'SILVER PIPELINE - EXECUTION INTERRUPTED')
        return e
    
    try:
        with open(file_path_silver / filename, mode='w', encoding='utf-8-sig', newline='' ) as final_customers_file:
            writer = csv.writer(final_customers_file) 
            writer.writerow(header)
            writer.writerows(final_list)
        
            log('info', f'Total of customers: {len(clean_rows)}')
            log('info', f'Total of customers kept: {len(final_list)}')
            log('info', f'Total of rejected customers: {rej_count}')
        
            log('info', f'File "customers.csv" updated/added to the "rejected" folder...')
            log('info', f'File "customers.csv" updated/added to the "silver" folder...')

    except FileNotFoundError as e:
        print(f'Error: File path to {filename} not found!')
        log('error', f'Error: File path to {filename} not found!')
        log('error', 'SILVER PIPELINE - EXECUTION INTERRUPTED')
        return e

## Cleans the equipments file
def clean_equipment(table):
    clean_rows = []

    for row in table:
        ## Corrects the model names
        row[1] = ((''.join(row[1])).strip()).replace('-',' ').title()

        if row[1] == 'Microwelder X2' or row[1] == 'Micro Welder X 2' or row[1] == 'Mw X2':
            row[1] = 'Micro Welder X2'

        elif row[1] == 'Castmaster 5':
            row[1] = 'Cast Master 5'

        elif row[1] == 'Gt Laser 20W' or row[1] == 'Gt Laser 20 W':
            row[1] = 'GT Laser 20W'

        elif row[1] == 'Printpro 3D':
            row[1] = 'Print Pro 3D'

        ## Corrects the dates
        row[3] = correct_date(row, 3)

        clean_rows.append(row)

    log('info', 'equipment.csv: Model name and Date formats cleaned successfully!')

    return clean_rows

## Checks for equipments with non-existing customers
def customer_not_in(customers_table, equipments_table, rejected_customers_ids):
    final_table_equipments = []
    count_start = len(equipments_table)
    count_rej_ne = 0
    count_rej_dup = 0

    c_ids = {id[0] for id in customers_table}
    non_existing_customers = [row + ["Customer_ID does not exist in source"] for row in equipments_table if row[2] not in c_ids]
    count_rej_ne = len(non_existing_customers)

    ## Checks if those customers might have been removed by the duplicates separation in customers.csv
    for row in non_existing_customers:
        if row[2] in rejected_customers_ids:
            row[4] = 'Customer_ID removed as a duplicate from customers.csv'
            count_rej_dup += 1
            count_rej_ne -= 1

    
    rejected_ids = [row[2] for row in non_existing_customers]

    ## Generates the final list without the rejected ones
    for f_row in equipments_table:
        if f_row[2] not in rejected_ids:
            final_table_equipments.append(f_row)

    count_kept = len(final_table_equipments)

    log('info', f'{count_start} rows in total, {count_kept} equipment rows kept, {count_rej_dup} equipments removed for duplicate customers, and {count_rej_ne} non-existing Customer_IDs removed.')
    
    return non_existing_customers, final_table_equipments

## Writes the equipments file
def write_file_equipments(filename, header, final_table_equipments, rejected_list):
    try:
        with open(file_path_silver / filename, mode='w', encoding='utf-8-sig', newline='' ) as equipments_file:
            writer = csv.writer(equipments_file)
            writer.writerow(header)
            writer.writerows(final_table_equipments)

    except FileNotFoundError as e:
        print(f'Error: File path to {filename} not found!')
        log('error', f'Error: File path to {filename} not found!')
        log('error', 'SILVER PIPELINE - EXECUTION INTERRUPTED')
        return e

    try:
        with open(file_path_rejected / filename, mode='w', encoding='utf-8-sig', newline='' ) as rejecteds_file:
            writer_rej = csv.writer(rejecteds_file)
            header_rej = header + ['reason']
            writer_rej.writerow(header_rej)
            writer_rej.writerows(rejected_list)

    except FileNotFoundError as e:
        print(f'Error: File path to {filename} not found!')
        log('error', f'Error: File path to {filename} not found!')
        log('error', 'SILVER PIPELINE - EXECUTION INTERRUPTED')
        return e

    log('info', f'File "equipment.csv" updated/added to the "rejected" folder...')
    log('info', f'File "equipment.csv" updated/added to the "silver" folder...')

## Cleans the tickets file and deduplicates it
def clean_tickets(table):
    clean_rows = []
    final_rows = []
    rejected_rows = []
    seen = set()

    for row in table:
        ## Cleans the status column
        row[4] = row[4].strip().title()
        if row[4] == 'Aberto':
            row[4] = 'Open'
        elif row[4] == 'Fechado':
            row[4] = 'Closed'

        ## Formats the date columns
        row[2] = correct_date(row, 2)
        row[3] = correct_date(row, 3)

        clean_rows.append(row)

        ## Identifies the unique ticket IDs
        if row[0] not in seen:
            seen.add(row[0])
            final_rows.append(row)
        else:
            rejected_rows.append(row + ['Duplicate Ticket ID'])

    log('info', f'tickets.csv: Status and Date formats cleaned successfully! {len(rejected_rows)} duplicate rows rejected.')

    return clean_rows, final_rows, rejected_rows

## Tickets separation
def tickets_separation(table, equipment_table):
    final_rows = []
    rejected_rows = []
    equipment_ids = [row[0] for row in equipment_table]
    count_true = 0
    count_false = 0

    for row in table:
        ## Separates the rows without opened_at date
        if row[2] == None:
            rejected_rows.append(row + ['No opening date'])
        ## Separates the rows where opened_at is later than closed_at
        elif (row[2] != None and row[3] != None) and (row[2] > row[3]):
            rejected_rows.append(row + ['Opened_at is later than closed_at']) 
        ## Separates the rows where status is closed but no closed_at date is informed
        elif row[4] == 'Closed' and row[3] == None:
            rejected_rows.append(row + ['Status closed but no closed_at date informed'])
        ## Separates the rows where Equipment ID does not exist in equipment.csv table
        elif row[1] not in equipment_ids:
            rejected_rows.append(row + ['Equipment ID does not exist in the silver layer equipment.csv table'])

        else:
            ## Checks for NULL status
            if (row[4] == None or row[4] == '') and (row[2] != None and row[3] != None):
                row[4] = 'Closed'

            ## Checks for status conflicts (Open or In Progress even though the closed at date is already filled)
            if (row[3] != None and row[4] == 'In Progress') or (row[3] != None and row[4] == 'Open'):
                row[4] = 'Closed'
                final_rows.append(row + [True])
                count_true += 1
            else:
                final_rows.append(row + [False])
                count_false += 1

    log('info', f'tickets.csv: {len(final_rows)} rows kept after separation. {len(rejected_rows)} rejected by the validation rules.')
    log('info', f'{count_true} rows with status conflict = True | {count_false} rows with status conflict = False')

    return final_rows, rejected_rows

## Writes the tickets file
def write_file_tickets(filename, header, final_table_tickets, rejected_list):
    try:
        with open(file_path_silver / filename, mode='w', encoding='utf-8-sig', newline='' ) as tickets_file:
            writer = csv.writer(tickets_file)
            writer.writerow(header + ['status_conflict'])
            writer.writerows(final_table_tickets)

    except FileNotFoundError as e:
        print(f'Error: File path to {filename} not found!')
        log('error', f'Error: File path to {filename} not found!')
        log('error', 'SILVER PIPELINE - EXECUTION INTERRUPTED')
        return e

    try:
        with open(file_path_rejected / filename, mode='w', encoding='utf-8-sig', newline='' ) as rejecteds_file:
            writer_rej = csv.writer(rejecteds_file)
            header_rej = header + ['reason']
            writer_rej.writerow(header_rej)
            writer_rej.writerows(rejected_list)

    except FileNotFoundError as e:
        print(f'Error: File path to {filename} not found!')
        log('error', f'Error: File path to {filename} not found!')
        log('error', 'SILVER PIPELINE - EXECUTION INTERRUPTED')
        return e

    log('info', f'File "tickets.csv" updated/added to the "rejected" folder...')
    log('info', f'File "tickets.csv" updated/added to the "silver" folder...')
        
## IT STARTS HERE:
log('init', 'SILVER PIPELINE - EXECUTION STARTED')

## Customers
header, table = read_csv('customers.csv')
clean_table = clean_customers(table)
final_table, rejecteds_table, rejecteds_count, customers_count, rejected_customers_ids = deduplicate_customers(clean_table)
write_file_customers('customers.csv', header, rejecteds_table, final_table, rejecteds_count, clean_table)

## Equipment
header, table = read_csv('equipment.csv') 
clean_table = clean_equipment(table) 
rejected_equipments, final_table_equipments = customer_not_in(final_table, clean_table, rejected_customers_ids)
write_file_equipments('equipment.csv', header, final_table_equipments, rejected_equipments)

## Tickets
header, table = read_csv('tickets.csv')
clean_table, final_table_tickets, rejecteds_table = clean_tickets(table)
final_rows, rejected_tickets = tickets_separation(final_table_tickets, final_table_equipments)
rejected_tickets = rejected_tickets + rejecteds_table
log('info', f'{len(clean_table)} rows in total. {len(final_rows)} kept. {len(rejected_tickets)} rejected.')
write_file_tickets('tickets.csv', header, final_rows, rejected_tickets)

log('end', 'SILVER PIPELINE - EXECUTION COMPLETED')