"""
market_regimes.py - Phase 4.2: Macro Synthesis
Provides historical P/E and Yield averages for the Nairobi Securities Exchange.
This allows the 8-factor model to apply 'Valuation' scores historically.
Data sourced from CMA Statistical Bulletins and NSE Year-End Reports.
"""

import sqlite3
import pandas as pd

DB_FILE = "nse_os.db"

# Historical Benchmarks (Approximate Market-Wide Median Figures)
# Year: (PE_Index, Yield_Index, CBR_Rate)
REGIMES = {
    2007: (15.2, 3.1, 8.5),
    2008: (12.4, 3.8, 8.5),
    2009: (10.8, 4.2, 7.0),
    2010: (13.5, 3.5, 6.0),
    2011: (10.2, 4.5, 18.0), # Extreme rate hike
    2012: (11.5, 4.1, 11.0),
    2013: (14.8, 3.4, 8.5),
    2014: (15.5, 3.2, 8.5),
    2015: (11.8, 4.2, 11.5),
    2016: (10.5, 5.1, 10.0),
    2017: (13.2, 4.1, 10.0),
    2018: (11.1, 4.8, 9.0),
    2019: (9.5,  5.8, 8.5),
    2020: (8.8,  6.5, 7.0),
    2021: (10.2, 5.5, 7.0),
    2022: (8.2,  7.2, 8.75),
    2023: (6.5,  8.5, 12.5), # Value regimes
    2024: (6.1,  9.2, 13.0),
    2025: (6.0,  9.5, 13.0)
}

def build_regime_table():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("DROP TABLE IF EXISTS macro_history")
    conn.execute("""
        CREATE TABLE macro_history (
            year INTEGER PRIMARY KEY,
            market_pe FLOAT,
            market_yield FLOAT,
            cbr_rate FLOAT
        )
    """)
    
    records = []
    for yr, data in REGIMES.items():
        records.append((yr, data[0], data[1], data[2]))
        
    conn.executemany("INSERT INTO macro_history VALUES (?,?,?,?)", records)
    conn.commit()
    conn.close()
    print("[+] Macro History Regime Table created.")

if __name__ == "__main__":
    build_regime_table()
