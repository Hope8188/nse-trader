"""
reconstruct_divs.py - Phase 4.1: Data Archeology
Extracts 18 years of dividend events by analyzing the Day-vs-Adjusted price delta.
This provides the 'Income' factor (Factor #3) for the 8-factor investment OS.
"""

import sqlite3
import pandas as pd
import numpy as np

DB_FILE = "nse_os.db"

def reconstruct():
    print("--- STARTING DIVIDEND ARCHAEOLOGY (2007-2025) ---")
    conn = sqlite3.connect(DB_FILE)
    
    # 1. Load entire history, filtering out zero prices
    query = "SELECT date, ticker, close, adj_price FROM historical_market_data WHERE close > 0 AND adj_price > 0 ORDER BY ticker, date"
    df = pd.read_sql(query, conn)
    
    if df.empty:
        print("[!] No valid data in historical_market_data. Ingest first.")
        return

    # 2. Identify adjustment events
    df['adj_ratio'] = df['adj_price'] / df['close']
    
    # Group by ticker to compute deltas
    # A change in the ratio indicates a dividend or split event.
    df['ratio_chg'] = df.groupby('ticker')['adj_ratio'].pct_change()
    
    # Threshold for a 'real' event vs noise
    # Dividends are typically 1-10% of price per event.
    # In 'Adjusted' pricing, the ratio decreases when a dividend is paid (retroactive adjustment).
    # Implied Yield = (Ratio_Before / Ratio_After) - 1
    
    # We look for significant shifts in the ratio.
    events = df[df['ratio_chg'].abs() > 0.001].copy()
    
    # Calculate implied dividend yield from the ratio shift
    # Note: This aggregates both dividends and the impact of splits (which we want to capture as return anyway).
    events['implied_yield'] = events['ratio_chg'].abs()
    
    print(f"[*] Found {len(events)} corporate action events across 18 years.")
    
    # 3. Save to a dedicated table
    conn.execute("DROP TABLE IF EXISTS historical_yields")
    conn.execute("""
        CREATE TABLE historical_yields (
            date TEXT,
            ticker TEXT,
            implied_yield FLOAT
        )
    """)
    
    events[['date', 'ticker', 'implied_yield']].to_sql('historical_yields', conn, if_exists='append', index=False)
    
    # 4. Statistical Summary
    summary = events.groupby('ticker')['implied_yield'].sum().sort_values(ascending=False)
    print("\n--- TOP INCOME GENERATORS (Calculated Implied Yield 2007-2025) ---")
    # This shows which stocks were 'cheapest' relative to their payouts
    print(summary.head(10))
    
    conn.commit()
    conn.close()
    print("\n[+] Success: historical_yields table hydrated.")

if __name__ == "__main__":
    reconstruct()
