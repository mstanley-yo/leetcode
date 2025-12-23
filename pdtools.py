import pandas as pd

def markdown_to_df(md_table: str) -> pd.DataFrame:
    """
    Parse a Markdown pipe table into a Pandas DataFrame.
    
    Example Markdown:
        | id | salary |
        | -- | ------ |
        | 1  | 100    |
    
    Returns:
        pd.DataFrame
    """
    # Split into non-empty lines
    lines = [line.strip() for line in md_table.strip().splitlines() if line.strip()]
    
    # Remove header separator line (the second line)
    header_line = lines[0]
    separator_line = lines[1]
    data_lines = lines[2:]
    
    # Helper to split a pipe-delimited line
    def parse_line(line):
        # remove leading/trailing pipes and split
        return [cell.strip() for cell in line.strip("|").split("|")]
    
    # Parse header
    columns = parse_line(header_line)
    
    # Parse rows
    rows = [parse_line(line) for line in data_lines]
    
    # Create DataFrame
    df = pd.DataFrame(rows, columns=columns)
    
    return df