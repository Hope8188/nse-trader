"""
historical_ingest.py - Universal offline CSV ingestor for NSE backtesting.
Bypasses Cloudflare API restrictions by standardizing local CSV dumps 
from AfricanFinancials, Kaggle, or Bloomberg into the SQLite OS.

Usage: 
1. Drop CSV/Excel files into the /data/ folder.
2. Run `python historical_ingest.py`
"""

import os
import sqlite3
import pandas as pd
import glob
from datetime import datetime
import re

DB_FILE = "nse_os.db"
DATA_DIR = "data"

def init_historical_schema(conn):
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS historical_prices (
            ticker TEXT,
            date TEXT,
            close REAL,
            volume INTEGER,
            PRIMARY KEY (ticker, date)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS historical_fundamentals (
            ticker TEXT,
            quarter TEXT,
            pe_ratio REAL,
            div_yield REAL,
            shares_outstanding REAL,
            market_cap REAL,
            PRIMARY KEY (ticker, quarter)
        )
    """)
    conn.commit()

def fuzzy_match_columns(df_columns, expected):
    """Maps vendor-specific columns to our strict OS schema."""
    mapping = {}
    for exp in expected:
        for col in df_columns:
            if re.search(exp, col, re.IGNORECASE):
                mapping[col] = exp
                break
    return mapping

def ingest_prices(file_path, conn):
    print(f"[*] Parsing prices from: {file_path}")
    df = pd.read_csv(file_path) if file_path.endswith('.csv') else pd.read_excel(file_path)
    
    # Attempt fuzzy mapping
    col_map = {}
    for c in df.columns:
        c_low = c.lower()
        if "tick" in c_low or "sym" in c_low: col_map[c] = "ticker"
        elif "date" in c_low or "time" in c_low: col_map[c] = "date"
        elif c_low == "close" or "price" in c_low: col_map[c] = "close"
        elif "vol" in c_low: col_map[c] = "volume"
        
    df.rename(columns=col_map, inplace=True)
    required = {"ticker", "date", "close"}
    if not required.issubset(set(df.columns)):
        print(f"[!] Invalid Columns. Found: {list(df.columns)}. Need: Ticker, Date, Close")
        return
        
    # Standardize formats
    df["ticker"] = df["ticker"].str.upper().str.strip()
    df["date"] = pd.to_datetime(df["date"]).dt.strftime('%Y-%m-%d')
    df["close"] = pd.to_numeric(df["close"], errors="coerce")
    if "volume" in df.columns:
        df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0)
    else:
        df["volume"] = 0
        
    df = df.dropna(subset=["ticker", "date", "close"])
    
    records = df[["ticker", "date", "close", "volume"]].values.tolist()
    cur = conn.cursor()
    cur.executemany("""
        INSERT OR REPLACE INTO historical_prices (ticker, date, close, volume)
        VALUES (?,?,?,?)
    """, records)
    conn.commit()
    print(f"[+] Loaded {len(records)} daily price records into SQLite.")

def ingest_fundamentals(file_path, conn):
    print(f"[*] Parsing fundamentals from: {file_path}")
    df = pd.read_csv(file_path) if file_path.endswith('.csv') else pd.read_excel(file_path)
    
    col_map = {}
    for c in df.columns:
        c_low = c.lower()
        if "tick" in c_low or "sym" in c_low: col_map[c] = "ticker"
        elif "quart" in c_low or "date" in c_low or "period" in c_low: col_map[c] = "quarter"
        elif "pe " in c_low or "p/e" in c_low or "earning" in c_low: col_map[c] = "pe_ratio"
        elif "yield" in c_low or "div" in c_low: col_map[c] = "div_yield"
    
    df.rename(columns=col_map, inplace=True)
    required = {"ticker", "quarter", "pe_ratio"}
    if not required.issubset(set(df.columns)):
        print(f"[!] Invalid Columns. Found: {list(df.columns)}. Need: Ticker, Quarter, PE")
        return
        
    df["ticker"] = df["ticker"].str.upper().str.strip()
    # Assume quarter is QX-YYYY or standard date
    df["pe_ratio"] = pd.to_numeric(df["pe_ratio"], errors="coerce")
    if "div_yield" in df.columns:
        df["div_yield"] = pd.to_numeric(df["div_yield"].str.replace('%',''), errors="coerce")
    else:
        df["div_yield"] = 0.0
        
    df = df.dropna(subset=["ticker", "quarter", "pe_ratio"])
    
    records = df[["ticker", "quarter", "pe_ratio", "div_yield"]].values.tolist()
    cur = conn.cursor()
    # Use 0 for missing shares/cap in raw fundamentals for now
    cur.executemany("""
        INSERT OR REPLACE INTO historical_fundamentals (ticker, quarter, pe_ratio, div_yield, shares_outstanding, market_cap)
        VALUES (?,?,?,?,0,0)
    """, records)
    conn.commit()
    print(f"[+] Loaded {len(records)} fundamental records into SQLite.")

def main():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
        print(f"[+] Created /{DATA_DIR}/ directory for offline CSVs.")
        print("[!] Please drop your AfricanFinancials or Kaggle CSVs here and re-run.")
        return
        
    files = glob.glob(os.path.join(DATA_DIR, "*.csv")) + glob.glob(os.path.join(DATA_DIR, "*.xlsx"))
    if not files:
        print("[!] No CSVs found in /data/. Drop your files there and re-run.")
        return
        
    conn = sqlite3.connect(DB_FILE)
    init_historical_schema(conn)
    
    for file in files:
        fname = os.path.basename(file).lower()
        if "price" in fname or "history" in fname:
            ingest_prices(file, conn)
        elif "fundament" in fname or "metric" in fname or "financial" in fname:
            ingest_fundamentals(file, conn)
        else:
            print(f"[?] Unknown file type for {fname}. Skipping. (Rename to include 'price' or 'fundament')")

    conn.close()
    print("\n[+] Ingestion complete. Run 'python backtest.py' to execute alpha validation against this real data.")

if __name__ == "__main__":
    main()
