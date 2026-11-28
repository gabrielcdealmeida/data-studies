import csv
from pathlib import Path
import shutil
import logging

logging.basicConfig(
    filename=Path(__file__).resolve().parent.parent / 'logs' / 'log.txt',
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s',
    datefmt="%Y-%m-%d %H:%M:%S"
)

class ColumnsError(Exception):
    pass

def read_files():
    logging.info("=" * 60)
    logging.info("BRONZE PIPELINE - EXECUTION STARTED")
    logging.info("=" * 60)

    ## Sets the file path
    file_root = Path(__file__).resolve().parent.parent
    file_path = file_root / 'data' / 'raw'
    file_path_bronze = file_root / 'data' / 'bronze'
    
    files = [
        file_path / 'customers.csv',
        file_path / 'equipment.csv',
        file_path / 'tickets.csv'
    ]

    ## Lists the desired columns for each file
    expected_columns = {
        'customers': ['customer_id', 'name', 'city', 'email'],
        'equipment': ['equipment_id', 'model', 'customer_id', 'install_date'],
        'tickets': ['ticket_id', 'equipment_id', 'opened_at', 'closed_at', 'status']
    }

    ## Initializes the missing columns dictionary
    missing_columns = {}

    ## Initializes the total rows dictioary
    total_rows_dict = {}

    ## Opens and verifies the existence of the desired files
    for file in files:
        table_name = file.stem
        logging.info("-" * 60)
        logging.info(f'Checking {file.name}...')

        try:

            ## Copies the file to the bronze layer
            shutil.copy2(
                file_path / file.name,
                file_path_bronze / file.name
            )
            logging.info(f'{file.name} copied to the bronze folder...')

            with file.open('r', encoding='utf-8-sig', newline='') as table:
                data = csv.reader(table)

                ## Gets the table's header
                header = next(data, [])

                ## Checks for broken rows, with additional or missing data
                rows_count = 0
                bad_rows = 0
                good_rows = 0

                for row in data:
                    rows_count += 1
                    
                    if len(row) > len(header) and header == expected_columns[file.stem]:
                        print(f'Unexpected additional data in row: {row[0]}')
                        logging.warning(f'Unexpected additional data in row: {row[0]}')
                        bad_rows += 1
                        
                    elif len(row) < len(header) and header == expected_columns[file.stem]:
                        print(f'Unexpected missing data in row: {row[0]}')
                        logging.warning(f'Unexpected missing data in row: {row[0]}')  
                        bad_rows += 1

                    else:
                        good_rows += 1
         

        except FileNotFoundError:
            print(f'Error: File "{file.name}" not found!')
            logging.error(f'Error: File "{file.name}" not found!')
            logging.info(("-" * 60))
            logging.info("Unsuccessful!")
            logging.error("BRONZE PIPELINE - EXECUTION INTERRUPTED")
            logging.info(("=" * 60) + '\n')
            return

        else:
            ## Verifies if the expected columns exist in the header
            expected = expected_columns.get(table_name, [])
            missing = [col for col in expected if col not in header]  
            missing_columns[table_name] = missing  

            if not any(missing_columns[table_name]):
                logging.info(f'No columns missing in {table_name}')
                print(f'No columns missing in {table_name}') 
            else:
                logging.warning(f'Columns {missing} missing in {table_name}')
                print(f'Columns {missing} missing in {table_name}')

            if header == expected_columns[file.stem]:
                print(f'Total of rows in table {file.name}: {rows_count}')
                print(f'Total of good rows in table {file.name}: {good_rows}')
                print(f'Total of bad rows in table {file.name}: {bad_rows}')

                logging.info(f'Total of rows in table {file.name}: {rows_count}')
                logging.info(f'Total of good rows in table {file.name}: {good_rows}')
                logging.info(f'Total of bad rows in table {file.name}: {bad_rows}')

                total_rows_dict[file.stem] = rows_count

    if any(missing_columns.values()):
        logging.info("-" * 60)
        logging.warning(f'Missing columns: {missing_columns}')

    logging.info("-" * 60)
    logging.info(f'Total of rows: {total_rows_dict}')
    logging.info("-" * 60)
    logging.info("BRONZE PIPELINE - EXECUTION COMPLETED")
    logging.info(("=" * 60) + '\n')

## Start
read_files()
        
        


