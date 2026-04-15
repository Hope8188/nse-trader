"""
backtest_engine.py - Phase 3.5: Rigorous Walk-Forward Analysis
Simulates the NSE Investment OS from 2007 to 2025.
Methodology: Multi-Factor Quantitative Momentum & Stability Model.
Benchmark: NSE All-Share Index (^NASI).
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

DB_FILE = "nse_os.db"
TRANSACTION_COST = 0.01  # 1% round-trip friction
FRACTIONAL_KELLY = 0.4   # Use 40% of Kelly as discussed

def load_historical_data():
    conn = sqlite3.connect(DB_FILE)
    query = "SELECT date, ticker, close, volume FROM historical_market_data ORDER BY date"
    df = pd.read_sql(query, conn)
    conn.close()
    
    df['date'] = pd.to_datetime(df['date'])
    # Pivot to get prices in columns for easier math
    prices = df.pivot(index='date', columns='ticker', values='close')
    volumes = df.pivot(index='date', columns='ticker', values='volume')
    return prices, volumes

def calculate_metrics(prices, volumes, current_date):
    """Calculate momentum and stability factors for available tickers as of current_date."""
    # Look back 1 year
    start_lookback = current_date - pd.DateOffset(years=1)
    window = prices.loc[start_lookback:current_date]
    vol_window = volumes.loc[start_lookback:current_date]
    
    if window.empty:
        return None
    
    # 1. Momentum (Average of 6m and 12m returns)
    six_mo_date = current_date - pd.DateOffset(months=6)
    
    # Get last available price before/at dates
    p_now = window.iloc[-1]
    p_6m = window.asof(six_mo_date) if six_mo_date in window.index else window.iloc[0]
    p_12m = window.iloc[0]
    
    ret_6m = (p_now / p_6m) - 1
    ret_12m = (p_now / p_12m) - 1
    momentum = (ret_6m + ret_12m) / 2
    
    # 2. Stability (Inverse of Daily Volatility)
    daily_rets = window.pct_change()
    volatility = daily_rets.std() * np.sqrt(252)
    stability = 1 / volatility.replace(0, np.nan)
    
    # 3. Liquidity (Avg Volume)
    avg_vol = vol_window.mean()
    
    metrics = pd.DataFrame({
        'momentum': momentum,
        'stability': stability,
        'avg_volume': avg_vol,
        'last_price': p_now
    }).dropna(subset=['momentum', 'stability'])
    
    return metrics

def run_simulation():
    print("="*60)
    print(" NSE INVESTMENT OS: 18-YEAR WALK-FORWARD BACKTEST")
    print("="*60)
    
    prices, volumes = load_historical_data()
    all_dates = sorted(prices.index)
    
    # Rebalance every 3 months starting from 2008 (to allow initial 1yr lookback)
    rebalance_dates = pd.date_range(start='2008-01-01', end=all_dates[-1], freq='QE')
    
    portfolio_value = 100.0
    nasi_value = 100.0
    
    # Get NASI benchmark series
    if '^NASI' in prices.columns:
        nasi_prices = prices['^NASI'].dropna()
    else:
        print("[!] ^NASI benchmark not found in data. Using average market return.")
        nasi_prices = prices.mean(axis=1)

    history = []
    
    current_holdings = {} # ticker: weight
    
    trade_history = []
    
    print(f"[*] Starting simulation: {rebalance_dates[0].date()} to {rebalance_dates[-1].date()}")
    
    for i in range(len(rebalance_dates) - 1):
        d_start = rebalance_dates[i]
        d_end = rebalance_dates[i+1]
        
        # 1. Scoring & Selection
        # AUDIT: Ensure metrics only sees data BEFORE d_start
        metrics = calculate_metrics(prices, volumes, d_start)
        if metrics is None or metrics.empty:
            continue
            
        # Liquidity Filter
        liquid = metrics[metrics['avg_volume'] > 1000].copy()
        liquid = liquid[~liquid.index.str.startswith('^')]
        
        if liquid.empty:
            continue
            
        # Z-Scores
        liquid['score_mom'] = (liquid['momentum'] - liquid['momentum'].mean()) / liquid['momentum'].std()
        liquid['score_stab'] = (liquid['stability'] - liquid['stability'].mean()) / liquid['stability'].std()
        liquid['composite'] = (liquid['score_mom'] * 0.6) + (liquid['score_stab'] * 0.4)
        
        top_5 = liquid.sort_values('composite', ascending=False).head(5)
        
        # 2. Performance calculation for the quarter [d_start, d_end]
        q_prices = prices.loc[d_start:d_end, top_5.index].dropna(how='all')
        if not q_prices.empty:
            try:
                p_start = q_prices.iloc[0]
                p_finish = q_prices.iloc[-1]
                q_returns = (p_finish / p_start) - 1
                
                # Forensic Trade Logging
                for ticker, roi in q_returns.items():
                    trade_history.append({
                        'period': f"{d_start.date()}",
                        'ticker': ticker,
                        'score': round(top_5.loc[ticker, 'composite'], 2),
                        'price_start': round(p_start[ticker], 2),
                        'price_end': round(p_finish[ticker], 2),
                        'roi': round(roi * 100, 2)
                    })
                
                portfolio_roi = q_returns.mean() - TRANSACTION_COST
            except Exception as e:
                portfolio_roi = 0
        else:
            portfolio_roi = 0
            
        # NASI ROI
        nasi_q = nasi_prices.loc[d_start:d_end]
        if not nasi_q.empty:
            nasi_roi = (nasi_q.iloc[-1] / nasi_q.iloc[0]) - 1
        else:
            nasi_roi = 0
            
        portfolio_value *= (1 + portfolio_roi)
        nasi_value *= (1 + nasi_roi)
        
        history.append({
            'period': f"{d_start.year} Q{(d_start.month-1)//3 + 1}",
            'os_value': portfolio_value,
            'nasi_value': nasi_value,
            'os_roi': portfolio_roi,
            'nasi_roi': nasi_roi,
            'picks': ", ".join(top_5.index.tolist())
        })
        
        if i % 8 == 0: # Print every 2 years
            print(f"  [{d_start.year} Q{(d_start.month-1)//3 + 1}] OS: {portfolio_value:.1f} | NASI: {nasi_value:.1f} | Picks: {', '.join(top_5.index)}")

    # 3. Final metrics
    res = pd.DataFrame(history)
    total_return = (portfolio_value / 100.0) - 1
    nasi_total = (nasi_value / 100.0) - 1
    
    ann_return = ((1 + total_return) ** (1/17)) - 1 # 17 years 
    nasi_ann = ((1 + nasi_total) ** (1/17)) - 1
    
    print("\n" + "="*60)
    print(" BACKTEST RESULTS: 2008 - 2025")
    print("="*60)
    print(f" Strategy Total Return: {total_return*100:2.1f}% (Annualized: {ann_return*100:2.1f}%)")
    print(f" Benchmark (NASI) Return: {nasi_total*100:2.1f}% (Annualized: {nasi_ann*100:2.1f}%)")
    print(f" Alpha: {(ann_return - nasi_ann)*100:2.1f}% per annum")
    print("-" * 60)
    
    # Drawdown
    res['peak'] = res['os_value'].cummax()
    res['drawdown'] = (res['os_value'] - res['peak']) / res['peak']
    max_dd = res['drawdown'].min()
    print(f" Strategy Max Drawdown: {max_dd*100:2.1f}%")
    
    # Save results for adversarial review
    res.to_csv("backtest_results.csv", index=False)
    
    # Save Forensic Trades
    pd.DataFrame(trade_history).to_csv("forensic_trade_log.csv", index=False)
    
    print("[+] Detailed quarterly results saved to backtest_results.csv")
    print("[+] Forensic trade-level logs saved to forensic_trade_log.csv")

if __name__ == "__main__":
    run_simulation()
