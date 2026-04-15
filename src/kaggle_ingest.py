"""
kaggle_ingest.py - Phase 3: Historical Data ETL
Ingests 19 years of NSE data from the Kaggle dataset into SQLite.
Handles: Date parsing (D-Mon-YY), Numeric cleaning, Sector mapping.
"""

import os
import sqlite3
import pandas as pd
import glob
from datetime import datetime

DB_FILE = "nse_os.db"
KAGGLE_DIR = r"..\kaggle_nse"

def _clean_numeric(val):
    if pd.isna(val) or val == "-":
        return 0.0
    if isinstance(val, str):
        # Remove commas, percentages, and whitespace
        val = val.replace(",", "").replace("%", "").strip()
        try:
            return float(val)
        except ValueError:
            return 0.0
    return float(val)

def _parse_date(date_str):
    """Handles various formats: '1/2/2007', '3-Jan-23', etc."""
    if not isinstance(date_str, str):
        return None
    for fmt in ("%m/%d/%Y", "%d/%m/%Y", "%d-%b-%y", "%Y-%b-%d", "%Y-%m-%d"):
        try:
            return datetime.strptime(date_str, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    # Fallback to pandas for difficult cases
    try:
        return pd.to_datetime(date_str, errors='coerce').strftime("%Y-%m-%d")
    except:
        return None

def ingest_kaggle_data():
    if not os.path.exists(KAGGLE_DIR):
        print(f"[!] Kaggle directory not found: {KAGGLE_DIR}")
        return

    csv_files = glob.glob(os.path.join(KAGGLE_DIR, "NSE_data_all_stocks_*.csv"))
    if not csv_files:
        print("[!] No CSV files found in Kaggle directory.")
        return

    print(f"[*] Found {len(csv_files)} historical CSV files. Starting robust ingestion...")

    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS historical_market_data (
            date TEXT,
            ticker TEXT,
            name TEXT,
            day_low REAL,
            day_high REAL,
            close REAL,
            previous REAL,
            change REAL,
            change_pct REAL,
            volume REAL,
            adj_price REAL,
            PRIMARY KEY (date, ticker)
        )
    """)
    conn.commit()

    total_rows = 0
    for file in sorted(csv_files):
        print(f"  [>] Processing {os.path.basename(file)}...")
        # Check encoding as some might be different
        try:
            df = pd.read_csv(file, encoding='utf-8')
        except UnicodeDecodeError:
            df = pd.read_csv(file, encoding='latin1')
        
        # Normalize columns to lowercase
        df.columns = [str(c).strip().lower() for c in df.columns]
        
        # Map columns flexibly
        col_map = {
            'date': 'date_raw',
            'code': 'ticker',
            'day price': 'close',
            'day price ': 'close',
            'previous': 'previous',
            'change': 'change',
            'change%': 'change_pct',
            'volume': 'volume',
            'adjusted price': 'adj_price',
            'adjust': 'adj_price',
            'name': 'name',
            'day low': 'day_low',
            'day high': 'day_high'
        }
        
        present_cols = {c: col_map[c] for c in col_map if c in df.columns}
        df = df.rename(columns=present_cols)
        
        if 'date_raw' not in df.columns:
            print(f"      [!] Skip: Missing 'date' column in {file}")
            continue

        df["date_clean"] = df["date_raw"].apply(_parse_date)
        df = df.dropna(subset=["date_clean", "ticker"])
        
        records = []
        for _, row in df.iterrows():
            records.append((
                row["date_clean"],
                str(row["ticker"]).strip().upper(),
                row.get("name", ""),
                _clean_numeric(row.get("day_low", 0)),
                _clean_numeric(row.get("day_high", 0)),
                _clean_numeric(row.get("close", 0)),
                _clean_numeric(row.get("previous", 0)),
                _clean_numeric(row.get("change", 0)),
                _clean_numeric(row.get("change_pct", 0)),
                _clean_numeric(row.get("volume", 0)),
                _clean_numeric(row.get("adj_price", 0))
            ))
        
        cur.executemany("""
            INSERT OR REPLACE INTO historical_market_data 
            (date, ticker, name, day_low, day_high, close, previous, change, change_pct, volume, adj_price)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, records)
        conn.commit()
        total_rows += len(records)
        print(f"      [+] Inserted {len(records)} rows.")

    conn.close()
    print(f"\n[+] Ingestion Complete. Total Rows: {total_rows}")

if __name__ == "__main__":
    ingest_kaggle_data()
