"""
forensic_cleaned_backtest.py - Phase 4.1: The Forensic Verdict
Re-runs the NSE strategy with a strict liquidity floor and outlier exclusion.
This script produces the 'Truth Baseline' to expose the phantom alpha.
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime

DB_FILE = "nse_os.db"
LIQUIDITY_FLOOR = 10000  # Hardened: Min 10,000 average daily volume
BLACKLIST = ['ORCH']     # Forensic exclusion of identified zombie tickers
TRANSACTION_COST = 0.01

def load_data():
    conn = sqlite3.connect(DB_FILE)
    query = "SELECT date, ticker, close, volume FROM historical_market_data ORDER BY date"
    df = pd.read_sql(query, conn)
    conn.close()
    df['date'] = pd.to_datetime(df['date'])
    prices = df.pivot(index='date', columns='ticker', values='close')
    volumes = df.pivot(index='date', columns='ticker', values='volume')
    return prices, volumes

def calculate_metrics(prices, volumes, current_date):
    start_lookback = current_date - pd.DateOffset(years=1)
    window = prices.loc[start_lookback:current_date]
    if window.empty: return None
    
    vol_window = volumes.loc[start_lookback:current_date]
    
    # Momentum (6m/12m avg)
    p_now = window.iloc[-1]
    p_12m = window.iloc[0]
    momentum = (p_now / p_12m) - 1
    
    # Stability
    daily_rets = window.pct_change()
    stability = 1 / (daily_rets.std() * np.sqrt(252)).replace(0, np.nan)
    
    metrics = pd.DataFrame({
        'momentum': momentum,
        'stability': stability,
        'avg_volume': vol_window.mean()
    }).dropna(subset=['momentum', 'stability'])
    
    return metrics

def run_cleaned_simulation():
    prices, volumes = load_data()
    rebalance_dates = pd.date_range(start='2008-01-01', end=prices.index[-1], freq='QE')
    
    portfolio_value = 100.0
    nasi_value = 100.0
    nasi_prices = prices['^NASI'].dropna() if '^NASI' in prices.columns else prices.mean(axis=1)
    
    history = []
    
    for i in range(len(rebalance_dates) - 1):
        d_start, d_end = rebalance_dates[i], rebalance_dates[i+1]
        
        metrics = calculate_metrics(prices, volumes, d_start)
        if metrics is None or metrics.empty: continue
        
        # APPLY FORENSIC FILTERS
        liquid = metrics[metrics['avg_volume'] >= LIQUIDITY_FLOOR].copy()
        liquid = liquid[~liquid.index.isin(BLACKLIST)] # Remove ORCH
        liquid = liquid[~liquid.index.str.startswith('^')]
        
        if liquid.empty:
            portfolio_roi = 0
        else:
            # Score
            liquid['score'] = (liquid['momentum'].rank() + liquid['stability'].rank()) / 2
            top_5 = liquid.sort_values('score', ascending=False).head(5)
            
            # ROI
            q_prices = prices.loc[d_start:d_end, top_5.index].dropna(how='all')
            if not q_prices.empty:
                returns = (q_prices.iloc[-1] / q_prices.iloc[0]) - 1
                portfolio_roi = returns.mean() - TRANSACTION_COST
            else:
                portfolio_roi = 0
                
        # Benchmark ROI
        nasi_q = nasi_prices.loc[d_start:d_end]
        nasi_roi = (nasi_q.iloc[-1] / nasi_q.iloc[0]) - 1 if not nasi_q.empty else 0
        
        portfolio_value *= (1 + portfolio_roi)
        nasi_value *= (1 + nasi_roi)
        
        history.append({
            'year': d_start.year,
            'os_value': portfolio_value,
            'nasi_value': nasi_value,
            'picks': ", ".join(top_5.index.tolist()) if not liquid.empty else "CASH"
        })

    res = pd.DataFrame(history)
    annual = res.groupby('year').last()
    
    print("\n" + "="*60)
    print(" FORENSIC VERDICT: CLEANED LIQUIDITY BACKTEST")
    print("="*60)
    print(annual[['os_value', 'nasi_value']])
    
    total_ann = ((portfolio_value / 100.0) ** (1/17)) - 1
    print(f"\nFinal Cleaned CAGR: {total_ann*100:.2f}%")
    print(f"Risk-Free Target: 10.00%")
    print(f"Verdict: {'FAILURE' if total_ann < 0.1 else 'MARGINAL PASS'}")
    print("="*60)

if __name__ == "__main__":
    run_cleaned_simulation()
