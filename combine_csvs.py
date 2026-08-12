"""
Combine all CSV files in a folder into a single CSV.

Usage:
    python combine_csvs.py

Edit LOGS_DIR and OUTPUT_FILE below, or pass them as command-line args:
    python combine_csvs.py /path/to/logs /path/to/output/combined.csv
"""

import sys
import glob
import os
import pandas as pd


def combine_csvs(logs_dir: str, output_file: str) -> None:
    csv_files = sorted(glob.glob(os.path.join(logs_dir, "*.csv")))

    if not csv_files:
        print(f"No CSV files found in: {logs_dir}")
        return

    print(f"Found {len(csv_files)} CSV files:")
    for f in csv_files:
        print(f"  - {os.path.basename(f)}")

    dataframes = []
    for f in csv_files:
        try:
            df = pd.read_csv(f)
            df["source_file"] = os.path.basename(f)  # optional: track origin
            dataframes.append(df)
        except Exception as e:
            print(f"Skipping {f} due to error: {e}")

    if not dataframes:
        print("No valid CSVs could be read.")
        return

    combined = pd.concat(dataframes, ignore_index=True)

    # Optional: drop exact duplicate rows (e.g. if same trade appears in
    # overlapping export files). Comment out if you don't want this.
    before = len(combined)
    combined = combined.drop_duplicates(
        subset=[c for c in combined.columns if c != "source_file"]
    )
    after = len(combined)
    if before != after:
        print(f"Dropped {before - after} duplicate rows.")

    os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
    combined.to_csv(output_file, index=False)
    print(f"\nCombined {len(combined)} rows into: {output_file}")


if __name__ == "__main__":
    default_logs_dir = "logs"
    default_output_file = "combined.csv"

    logs_dir = sys.argv[1] if len(sys.argv) > 1 else default_logs_dir
    output_file = sys.argv[2] if len(sys.argv) > 2 else default_output_file

    combine_csvs(logs_dir, output_file)