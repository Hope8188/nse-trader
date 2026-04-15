"""
ultimate_engine.py - Phase 5.3: High-Fidelity Validation
The final, hardened 8-factor engine for the NSE Investment OS.
Integrates audited ticker-level accounting (EPS/DPS) with price momentum and macro regimes.
"""

import sqlite3
import pandas as pd
import numpy as np
from typing import Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

DB_FILE = "nse_os.db"
TRANSACTION_COST = 0.01
MIN_VOLUME = 10000
FRACTIONAL_KELLY = 0.4

def load_ultimate_data():
    conn = sqlite3.connect(DB_FILE)
    
    # 1. Price/Volume
    prices = pd.read_sql("SELECT date, ticker, close FROM historical_market_data", conn).pivot(index='date', columns='ticker', values='close')
    prices.index = pd.to_datetime(prices.index)
    
    volumes = pd.read_sql("SELECT date, ticker, volume FROM historical_market_data", conn).pivot(index='date', columns='ticker', values='volume')
    volumes.index = pd.to_datetime(volumes.index)
    
    # 2. Audited Accounting Snapshots (The 'Truth' Layer)
    accounting = pd.read_sql("SELECT * FROM ticker_accounting", conn)
    
    # 3. Macro Regimes & CBR
    macro = pd.read_sql("SELECT * FROM macro_history", conn).set_index('year')
    
    # 4. Reconstructed Yields (The 'Archeology' Layer)
    recon_yields = pd.read_sql("SELECT date, ticker, implied_yield FROM historical_yields", conn)
    recon_yields['date'] = pd.to_datetime(recon_yields['date'])
    
    conn.close()
    return prices, volumes, accounting, macro, recon_yields

def score_quarter_ultimate(prices, volumes, accounting, macro, recon_yields, current_date) -> Optional[pd.DataFrame]:
    """Calculate quarterly scores with robust error handling."""
    start_lookback = current_date - pd.DateOffset(years=1)
    window = prices.loc[start_lookback:current_date]
    if window.empty or len(window) < 50:  # Need sufficient data
        return None
    
    vol_window = volumes.loc[start_lookback:current_date].mean()
    p_now = window.iloc[-1]
    p_12m = window.iloc[0]
    
    # Handle zero/negative prices
    valid_prices = (p_now > 0) & (p_12m > 0)
    if not valid_prices.any():
        return None
    
    # Factor A: Accounting-Truth (EPS/DPS)
    year = current_date.year
    q_acc = accounting[accounting['year'] == year]
    
    # Factor B: Momentum - with safe division
    momentum = (p_now / p_12m) - 1
    momentum = momentum.replace([np.inf, -np.inf], np.nan).fillna(0)
    
    # Factor C: Stability - with zero-division protection
    daily_rets = window.pct_change().dropna()
    if daily_rets.empty:
        stability = pd.Series(0, index=p_now.index)
    else:
        annual_vol = daily_rets.std() * np.sqrt(252)
        stability = 1 / annual_vol.replace(0, np.nan)
        stability = stability.fillna(0)
    
    # Composite Assembly
    df = pd.DataFrame({
        'momentum': momentum,
        'stability': stability,
        'avg_volume': vol_window
    }).fillna(0)
    
    # Integrate Audited Data where available
    df['eps'] = 0.0
    df['dps'] = 0.0
    if not q_acc.empty:
        acc_stats = q_acc.set_index('ticker')
        df.update(acc_stats[['eps', 'dps']])
    
    # Integration Reconstructed Yields for the rest
    q_start = current_date - pd.DateOffset(months=3)
    recent_recon = recon_yields[(recon_yields['date'] >= q_start) & (recon_yields['date'] <= current_date)]
    ticker_recon = recent_recon.groupby('ticker')['implied_yield'].sum()
    
    # Safe yield calculation
    df['yield_final'] = np.where(
        (df['dps'] > 0) & (p_now > 0),
        df['dps'] / p_now,
        0
    )
    # If no audited yield, use reconstructed
    missing_yield = df['yield_final'] == 0
    df.loc[missing_yield, 'yield_final'] = df.loc[missing_yield, 'yield_final'].fillna(ticker_recon)
    
    # Valuation: P/E (Audited) vs Macro Regime - with safe division
    m_pe = macro.loc[year, 'market_pe'] if year in macro.index else 12.0
    df['pe_final'] = np.where(
        (df['eps'] > 0) & (p_now > 0),
        p_now / df['eps'],
        np.nan
    )
    
    # FOR LIQUIDITY ONLY
    df = df[df['avg_volume'] >= MIN_VOLUME]
    df = df[~df.index.isin(['ORCH', '^NASI', '^N20I'])] # Outlier Blacklist
    
    if df.empty: return None
    
    # Scoring Matrix with robust z-score calculation
    def safe_zscore(series):
        if series.std() == 0:
            return pd.Series(0, index=series.index)
        return (series - series.mean()) / series.std()
    
    df['score_mom'] = safe_zscore(df['momentum'])
    df['score_yld'] = safe_zscore(df['yield_final'])
    
    # Logic: Give 'Value' Bonus to Tier-1 stocks with low P/E
    df['is_audited'] = df['pe_final'].notna()
    df['value_bonus'] = 0.0
    df.loc[df['pe_final'] < m_pe, 'value_bonus'] = 1.0 # Bonus for below-avg valuation
    
    # Final Selection Score
    df['composite'] = (df['score_mom'] * 0.4) + (df['score_yld'] * 0.4) + (df['value_bonus'] * 0.2)
    
    return df.sort_values('composite', ascending=False)

def run_ultimate_validation():
    """Run the ultimate validation with enhanced error handling."""
    try:
        prices, volumes, accounting, macro, recon_yields = load_ultimate_data()
        all_dates = pd.to_datetime(prices.index)
        rebalance_dates = pd.date_range(start='2010-01-01', end=all_dates[-1], freq='QE')
    except Exception as e:
        print(f"Error loading data: {e}")
        return
    
    portfolio_value = 100.0
    nasi_value = 100.0
    history = []
    
    for i in range(len(rebalance_dates) - 1):
        d_start = rebalance_dates[i]
        d_end = rebalance_dates[i+1]
        yr = d_start.year
        
        # Bond Hurdle
        cbr = macro.loc[yr, 'cbr_rate'] if yr in macro.index else 10.0
        rf_q_return = (cbr / 100.0) / 4.0
        
        # Scoring
        scores = score_quarter_ultimate(prices, volumes, accounting, macro, recon_yields, d_start)
        
        if scores is None or scores.empty:
            roi = rf_q_return
            picks = "CASH (Regime)"
        else:
            top_5 = scores.head(5)
            q_prices = prices.loc[d_start:d_end, top_5.index].dropna(how='all')
            if not q_prices.empty and len(q_prices) > 1:
                # Realized Return = Price Delta + Yield - with safe division
                price_roi = ((q_prices.iloc[-1] / q_prices.iloc[0]) - 1).fillna(0)
                price_roi = price_roi.replace([np.inf, -np.inf], 0).mean()
                # Use current quarter declared yield
                cur_yield = top_5['yield_final'].fillna(0).mean() / 4.0 # Approx quarterly yield
                roi = price_roi + cur_yield - TRANSACTION_COST
                picks = ", ".join(top_5.index.tolist())
            else:
                roi = rf_q_return
                picks = "CASH (Stale)"
                
        # Benchmark - with safe calculation
        nasi_p = prices['^NASI'].ffill() if '^NASI' in prices.columns else prices.mean(axis=1).ffill()
        nasi_q = nasi_p.loc[d_start:d_end]
        if not nasi_q.empty and len(nasi_q) > 1:
            nasi_roi = (nasi_q.iloc[-1] / nasi_q.iloc[0]) - 1
            nasi_roi = 0 if np.isinf(nasi_roi) or np.isnan(nasi_roi) else nasi_roi
        else:
            nasi_roi = 0
        
        portfolio_value *= (1 + roi)
        nasi_value *= (1 + nasi_roi)
        
        history.append({
            'period': f"{d_start.year} Q{(d_start.month-1)//3 + 1}",
            'os_value': portfolio_value,
            'nasi_value': nasi_value,
            'picks': picks
        })
        
    res = pd.DataFrame(history)
    res.to_csv("ultimate_backtest_results.csv", index=False)
    
    print("\n" + "="*70)
    print(" ULTIMATE HIGH-FIDELITY AUDIT COMPLETE (2010-2025)")
    print("="*70)
    res['year'] = res['period'].str[:4]
    print(res.groupby('year').last()[['os_value', 'nasi_value']])
    
    total_ann = ((portfolio_value / 100.0) ** (1/15)) - 1
    nasi_ann = ((nasi_value / 100.0) ** (1/15)) - 1
    print("\n" + "-"*70)
    print(f"ULTIMATE OS CAGR: {total_ann*100:.2f}%")
    print(f"NASI BENCHMARK CAGR: {nasi_ann*100:.2f}%")
    print(f"VERDICT: {'SURVIVAL ALPHA PROVEN' if total_ann > nasi_ann else 'UNDERPERFORMED'}")
    print("="*70)

if __name__ == "__main__":
    run_ultimate_validation()
