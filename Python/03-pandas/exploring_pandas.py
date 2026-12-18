import pandas as pd
from pathlib import Path

def load_csv(file_path: Path) -> pd.DataFrame:
    '''Loads a CSV file into a Pandas DataFrame.
    
    Args:
        file_path: Path to the CSV file.

    Returns:
        Loaded Pandas DataFrame.
    '''
    df: pd.DataFrame = pd.read_csv(file_path)
    return df

def inspect_data(df: pd.DataFrame) -> None:
    '''Print basic shape, column types, and missing value counts.

    Args: 
        df: Pandas DataFrame to inspect.
    '''

    print('Shape (rows, columns):', df.shape)
    print('\nColumn Types:\n', df.dtypes)
    print('\nMissing Values:\n', df.isna().sum())
    print('\nFirst Rows:\n', df.head())

def select_columns(df: pd.DataFrame, names: list[str]) -> pd.DataFrame:
    '''Selects specific columns from a pandas DataFrame
    
    Args:
        df: Original pandas DataFrame
        names: Desired columns' names

    Returns:
        DataFrame containing only the requested columns.
    '''

    selected_df: pd.DataFrame = df[names]

    return selected_df

def filter_rows(df: pd.DataFrame, column: str, value: int) -> pd.DataFrame:
    '''Filter the rows according to the value criteria

    Args:
        df: Original pandas DataFrame
        column: Name of the column to filter on
        value: Integer value used for filtering
    
    Returns:
        DataFrame containing only the rows that fulfill the criteria.
    '''

    filtered_df: pd.DataFrame = df[df[column] > value]

    return filtered_df

def aggregate_by_group(df: pd.DataFrame, column: str) -> pd.DataFrame:
    ''' Aggregates data from a DataFrame according to the given column

    Args:
        df: Original pandas Dataframe
        column: Name of the column to be used

    Returns:
        A pandas DataFrame with the aggregated data.
    '''

    aggregated_df: pd.DataFrame = df.groupby(column).size().reset_index(name='count')

    return aggregated_df

def clean_text_column(df: pd.DataFrame, column: str) -> pd.DataFrame:
    '''Cleans the text in the given column and standardizes the data. It considers the output to have the '.str.strip().str.title()' format.
    
    Args:
        df: Original pandas DataFrame
        column: Name of the column to be used

    Returns:
        A pandas DataFrame with a clean column
    '''

    corrections: dict[str, str] = {
        'Cast Master-5': 'Cast Master 5',
        'Castmaster 5': 'Cast Master 5',
        'Gt Laser 20 W': 'GT Laser 20W',
        'Gt-Laser 20W': 'GT Laser 20W',
        'Gt-Laser-20W': 'GT Laser 20W',
        'Micro Welder X-2': 'Micro Welder X2',
        'Microwelder X2': 'Micro Welder X2',
        'Mw-X2': 'Micro Welder X2',
        'Printpro 3D': 'Print Pro 3D'
    }

    clean_df: pd.DataFrame = df.copy()
    clean_df[column] = clean_df[column].str.strip().str.title()
    clean_df[column] = clean_df[column].replace(corrections)

    return clean_df
    
def parse_date_column(df: pd.DataFrame, column: str) -> pd.DataFrame:
    '''Standardizes the date formats present in the given column
    
    Args:
        df: Original pandas DataFrame
        column: Name of the column to be used

    Returns:
        A pandas DataFrame with standardized date format
    '''

    clean_df: pd.DataFrame = df.copy()
    clean_df[column] = pd.to_datetime(clean_df[column], format='mixed', dayfirst=True, errors='coerce')

    return clean_df

if __name__ == "__main__":
    ## Sets the file path for the desired csv file
    base_dir: Path = Path(__file__).resolve().parent
    csv_path: Path = base_dir / "equipment.csv"

    df_equipment: pd.DataFrame = load_csv(csv_path)

    ## Inspects the raw data information and table properties
    inspect_data(df_equipment)

    ## Selects specific columns to be shown
    columns_names = ['model', 'equipment_id', 'install_date']
    print('\n',select_columns(df_equipment, columns_names))

    ## Filters rows according to the given criteria
    print('\n', filter_rows(df_equipment, 'equipment_id', 10))

    ## Standardizes the text from the model column
    clean_df = clean_text_column(df_equipment, 'model')

    ## Groups the data by the given column
    print('\n', aggregate_by_group(clean_df, 'model'))

    ## Standardizes the date format from the install_date column
    parsed_dates_df = parse_date_column(df_equipment, 'install_date')
    print('\n',select_columns(parsed_dates_df, columns_names))