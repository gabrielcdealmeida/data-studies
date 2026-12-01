import csv
from pathlib import Path
import logging
import sys

logging.basicConfig(
    filename=Path(__file__).resolve().parent.parent / 'logs' / 'log.txt',
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s',
    datefmt="%Y-%m-%d %H:%M:%S"
)

logging.info('\n')
logging.info("=" * 60)
logging.info("SILVER PIPELINE - EXECUTION STARTED")
logging.info("=" * 60)

file_root = Path(__file__).resolve().parent.parent
file_path = file_root / 'data' / 'bronze'
file_path_silver = file_root / 'data' / 'silver'
file_path_rejected = file_root / 'data' / 'rejected'

try:
    ## Open, fixes the 'customers.csv' table, and writes a new file on the silver folder
    with open(file_path / 'customers.csv', mode='r', encoding='utf-8-sig', newline='' ) as customers_file:
        logging.info("-" * 60)
        logging.info(f'Checking customers.csv...')
        
        data = csv.reader(customers_file)
        header = next(data)
        
        clean_rows = []
        rejected_rows = []
        seen = set()

        final_rows = []

        for row in data:
            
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

            if '@' not in row[3] or row[3] == '' or '@@' in row[3]:
                logging.info("-" * 60)
                logging.warning(f'Invalid email address! "{row[3]}". New value = Empty')
                row[3] = ''

            ## Adds the clean rows to a list
            clean_rows.append(row)

        logging.info("-" * 60)
        logging.info('customers.csv: Name, City and Email cleaned successfully!')
        logging.info(("-" * 60))

except FileNotFoundError:
    print(f'Error: File "customers.csv" not found!')
    logging.error(f'Error: File "customers.csv" not found!')
    logging.info(("-" * 60))
    logging.info("Unsuccessful!")
    logging.error("SILVER PIPELINE - EXECUTION INTERRUPTED")
    logging.info(("=" * 60) + '\n')
    sys.exit(1)
    
else:
    ## Looks for duplicate customers and stores the rejected rows
        ## Sorts the list leaving empty email addressess at last
    clean_rows = sorted(clean_rows, key=lambda row: row[3] == '')

    rej_count = 0

    for c_row in clean_rows:
        ## Compares the name and city, the two requirements to determine duplicity
        key = (c_row[1], c_row[2])

        if key not in seen:
            seen.add(key)
        else:
            ## Counts how many duplicates were there
            rej_count += 1
            logging.warning(f'Rejected duplicate!: ID {c_row[0]}, {c_row[1]}')
            rejected_rows.append(c_row + ['Duplicate customer'])

    ## Writes the duplicates on the rejected customers file
    with open(file_path_rejected / 'customers.csv', mode='w', encoding='utf-8-sig', newline='' ) as rejected_customers_file:
        writer_rej = csv.writer(rejected_customers_file)
        header_rej = header + ['reason']
        writer_rej.writerow(header_rej)
        writer_rej.writerows(rejected_rows)

    logging.info(("-" * 60))
    logging.info((f'Total of rejected customers: {rej_count}'))
    logging.info(("-" * 60))
    logging.info((f'File "customers.csv" updated/added to the "rejected" folder...'))
    logging.info(("-" * 60))

    ## Writes the clean data on the silver layer, ignoring the rejected customers
    rejected_ids = {row[0] for row in rejected_rows}
    clean_rows = sorted(clean_rows, key=lambda row: int(row[0]), reverse=False)

    for f_row in clean_rows:
        if f_row[0] not in rejected_ids:
            final_rows.append(f_row)

    with open(file_path_silver / 'customers.csv', mode='w', encoding='utf-8-sig', newline='' ) as clean_customers_file:
        writer = csv.writer(clean_customers_file) 
        writer.writerow(header)
        writer.writerows(final_rows)

    logging.info(("-" * 60))
    logging.info((f'File "customers.csv" updated/added to the "silver" folder...'))
    logging.info(("-" * 60))
        

