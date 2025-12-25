import pandas as pd
import argparse
import os

def process_data(input_file, output_file):
    if not os.path.exists(input_file):
        print(f"Error: Input file {input_file} not found.")
        return

    print(f"Reading {input_file}...")
    try:
        df = pd.read_csv(input_file)
    except Exception as e:
        print(f"Error reading CSV: {e}")
        return

    print("Columns found:", df.columns.tolist())

    # Target columns for stats.csv:
    # Name,Rating,Position,League,Nation,PAC,SHO,PAS,DRI,DEF,PHY
    
    # Mapping from Raw -> Target
    # Raw columns from scraper: ['ID', 'Name', 'Rating', 'Price', 'PercentageChange', 'SkillsMoves', 'WeakFoot',
    #               'Pace', 'Shooting', 'Passing', 'Dribbling', 'Defending',
    #               'Physicality', 'Height', 'Division', 'Inches', 'Popularity', 
    #               'BaseStats', 'IngameStats', 'Nothing', 'Position', 'Club',
    #               'Country', 'League', ...]

    # We need to clean up data.
    # 1. Rating: convert to int
    df['Rating'] = pd.to_numeric(df['Rating'], errors='coerce')
    
    # 2. Stats: convert to int
    stats = ['Pace', 'Shooting', 'Passing', 'Dribbling', 'Defending', 'Physicality']
    for s in stats:
         df[s] = pd.to_numeric(df[s], errors='coerce')

    # 3. Rename columns
    rename_map = {
        'Pace': 'PAC',
        'Shooting': 'SHO',
        'Passing': 'PAS',
        'Dribbling': 'DRI',
        'Defending': 'DEF',
        'Physicality': 'PHY',
        'Country': 'Nation' 
    }
    df = df.rename(columns=rename_map)

    # 4. Select final columns
    final_cols = ['Name', 'Rating', 'Position', 'League', 'Nation', 'PAC', 'SHO', 'PAS', 'DRI', 'DEF', 'PHY']
    
    # Filter valid rows (must have Rating and Position)
    valid_df = df.dropna(subset=['Rating', 'Position'])
    
    # Sort by Rating desc
    valid_df = valid_df.sort_values(by='Rating', ascending=False)
    
    # Save
    print(f"Saving {len(valid_df)} rows to {output_file}...")
    valid_df[final_cols].to_csv(output_file, index=False)
    print("Done.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/raw_futbin.csv")
    parser.add_argument("--output", default="data/stats.csv")
    args = parser.parse_args()
    
    process_data(args.input, args.output)
