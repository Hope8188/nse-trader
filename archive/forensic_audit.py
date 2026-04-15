"""
forensic_audit.py - Research script for the Phase 4 Forensic Audit.
Investigates the 2024 outlier and prepares trade-level logs.
"""
import sqlite3
import pandas as pd
import os

DB_FILE = "nse_os.db"

def audit_2024_outlier():
    print("--- FORENSIC AUDIT: 2024 OUTLIER ANALYSIS ---")
    conn = sqlite3.connect(DB_FILE)
    
    # 1. Investigate the most aggressive 2024 picks
    # Picks were: EVRD, BAMB, COOP, SCBK, ABSA
    tickers = ['EVRD', 'BAMB', 'COOP', 'SCBK', 'ABSA']
    
    summary = []
    for t in tickers:
        df = pd.read_sql(f"SELECT date, close FROM historical_market_data WHERE ticker='{t}' AND date LIKE '2024%' ORDER BY date", conn)
        if not df.empty:
            p_start = df['close'].iloc[0]
            p_end = df['close'].iloc[-1]
            max_p = df['close'].max()
            min_p = df['close'].min()
            
            # Check for sudden price jumps (> 100% in one day)
            df['prev'] = df['close'].shift(1)
            df['daily_ret'] = (df['close'] / df['prev']) - 1
            anomalies = df[df['daily_ret'].abs() > 0.5] # 50% move in a day
            
            summary.append({
                'Ticker': t,
                'Start': p_start,
                'End': p_end,
                'ROI': round(((p_end/p_start)-1)*100, 2),
                'DailyAnoms': len(anomalies)
            })
            if not anomalies.empty:
                print(f"[!] Anomalies caught for {t}:")
                print(anomalies[['date', 'close', 'daily_ret']])
    
    print("\n2024 Ticker Performance Range:")
    print(pd.DataFrame(summary).to_string(index=False))
    
    # 2. Benchmark Check
    nasi = pd.read_sql("SELECT date, close FROM historical_market_data WHERE ticker='^NASI' AND date LIKE '2024%' ORDER BY date", conn)
    if not nasi.empty:
        n_start = nasi['close'].iloc[0]
        n_end = nasi['close'].iloc[-1]
        print(f"\nBenchmark NASI 2024 performance: {((n_end/n_start)-1)*100:.2f}%")
        
    conn.close()

if __name__ == "__main__":
    audit_2024_outlier()
