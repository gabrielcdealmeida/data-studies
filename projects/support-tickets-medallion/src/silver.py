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
        logging.info("-" * 60)
        logging.info(string)

    elif level == 'warning':
        logging.info("-" * 60)
        logging.warning(string)

    elif level == 'error':
        logging.info("-" * 60) 
        logging.error(string)

    elif level == 'init':
        logging.info('\n')
        logging.info("=" * 60) 
        logging.info(string)
        logging.info("=" * 60)

## Reads the CSV file
def read_csv(filename):
    table = []
    header = []

    try:
        with open(file_path / filename, mode='r', encoding='utf-8-sig', newline='' ) as file:
                log('info', f'Checking {filename}...')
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
        flag = False
        try:
            parsed_date = dt.strptime(row[3], '%d/%m/%Y')
            row[3] = parsed_date.strftime('%Y-%m-%d')
            flag = False
        except ValueError:
            pass
            flag = True

        try:
            parsed_date = dt.strptime(row[3], '%d-%b-%Y')
            row[3] = parsed_date.strftime('%Y-%m-%d')
            flag = False
        except ValueError:
            pass
            flag = True

        try:
            parsed_date = dt.strptime(row[3], '%Y-%m-%d')
            row[3] = parsed_date.strftime('%Y-%m-%d')
            flag = False
        except ValueError:
            pass
            flag = True

        if flag == True:
            row[3] = ''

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

    log('info', f'{count_kept} equipment rows kept, {count_rej_dup} customers removed as duplicates, and {count_rej_ne} non-existing Customer_IDs removed.')
    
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


