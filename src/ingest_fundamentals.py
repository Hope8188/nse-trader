"""
ingest_fundamentals.py - Phase 5.2
Ingests the harvested high-fidelity fundamentals (EPS, DPS) into SQLite.
Creates the 'ticker_accounting' table for the 8-factor machine.
"""

import sqlite3
import pandas as pd
import os
from typing import Optional

DB_FILE = "nse_os.db"
CSV_FILE = "v3.5_core_fundamentals.csv"

def validate_csv_data(df: pd.DataFrame) -> bool:
    """Validate CSV data structure and content."""
    required_columns = ['year', 'ticker', 'eps', 'dps']
    
    # Check columns
    if not all(col in df.columns for col in required_columns):
        missing = [col for col in required_columns if col not in df.columns]
        print(f"[!] Missing required columns: {missing}")
        return False
    
    # Check data types and validity
    if df['year'].isnull().any() or (df['year'] < 2000).any() or (df['year'] > 2030).any():
        print("[!] Invalid year values detected")
        return False
    
    if df['ticker'].isnull().any() or (df['ticker'] == '').any():
        print("[!] Invalid ticker symbols detected")
        return False
    
    if (df['eps'] < 0).any() or (df['dps'] < 0).any():
        print("[!] Negative EPS/DPS values detected")
        return False
    
    return True

def ingest() -> bool:
    """Ingest audited fundamentals with robust error handling."""
    print("--- INGESTING AUDITED FUNDAMENTALS ---")
    
    # Check if CSV file exists
    if not os.path.exists(CSV_FILE):
        print(f"[!] CSV file not found: {CSV_FILE}")
        return False
    
    conn = None
    try:
        df = pd.read_csv(CSV_FILE)
        print(f"[*] Loaded {len(df)} financial snapshots from {CSV_FILE}")
        
        # Validate data
        if not validate_csv_data(df):
            return False
        
        # Clean and standardize data
        df['ticker'] = df['ticker'].str.strip().str.upper()
        df = df.drop_duplicates(subset=['year', 'ticker'], keep='last')
        
        conn = sqlite3.connect(DB_FILE)
        
        # Create table
        conn.execute("DROP TABLE IF EXISTS ticker_accounting")
        conn.execute("""
            CREATE TABLE ticker_accounting (
                year INTEGER,
                ticker TEXT,
                eps FLOAT,
                dps FLOAT,
                PRIMARY KEY (year, ticker)
            )
        """)
        
        df.to_sql('ticker_accounting', conn, if_exists='append', index=False)
        conn.commit()
        print("[+] Success: ticker_accounting table hydrated.")
        
        # Verification check
        cur = conn.cursor()
        cur.execute("SELECT ticker, COUNT(*) FROM ticker_accounting GROUP BY ticker ORDER BY ticker")
        print("\nSummary of Audited History Captured:")
        for row in cur.fetchall():
            print(f"  - {row[0]}: {row[1]} fiscal years")
        
        return True
            
    except pd.errors.EmptyDataError:
        print(f"[!] CSV file is empty: {CSV_FILE}")
        return False
    except Exception as e:
        print(f"[!] Error during ingestion: {e}")
        return False
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    ingest()
