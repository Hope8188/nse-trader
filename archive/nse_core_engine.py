import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

DB_NAME = "nse_alpha.db"

class NSEOperatingSystem:
    def __init__(self):
        self.conn = sqlite3.connect(DB_NAME)
        self.macro_regime = None
        self.cluster_limits = {"Financials": 2, "Insurance": 1, "Energy": 2, "Technology": 2}
        
    def assess_macro_regime(self):
        """Phase 1: Macro Filter."""
        query = "SELECT regime_classification FROM Macro_Indicators ORDER BY date DESC LIMIT 1"
        try:
            regime = pd.read_sql(query, self.conn).iloc[0]['regime_classification']
            self.macro_regime = regime
            print(f"[MACRO] Current Engine State Locked to: {regime} Regime")
        except:
            print("[MACRO] Warning: No Macro data. Defaulting to 'Neutral'.")
            self.macro_regime = "Neutral"

    def fetch_fundamental_factors(self):
        """Extracts data and preps it for scoring."""
        # For a full live system, this reads from Quarterly_Financials.
        # Here we mock the precise Q2 2026 data we analyzed.
        data = {
            "ticker": ["KCB", "EQTY", "COOP", "SCOM", "BRIT", "CIC", "KPLC"],
            "pe_ratio": [4.1, 3.63, 4.5, 11.2, 5.2, 6.1, 3.9],
            "pb_ratio": [0.7, 1.1, 0.9, 3.4, 0.8, 1.2, 0.4],
            "dividend_yield": [8.5, 7.2, 9.8, 6.1, 0.0, 0.0, 0.0],
            "eps_growth": [15, 12, 11, 8, 25, -25, 50], # CIC reflects profit warning
            "risk_cluster": ["Financials", "Financials", "Financials", "Technology", "Insurance", "Insurance", "Energy"]
        }
        df = pd.DataFrame(data)
        
        # Calculate Momentum from Daily_Prices (Vectorized NumPy)
        momentum_scores = []
        for ticker in df['ticker']:
            try:
                prices = pd.read_sql(f"SELECT close FROM Daily_Prices WHERE ticker='{ticker}' ORDER BY date DESC LIMIT 60", self.conn)
                if len(prices) > 30:
                    ma_20 = prices['close'][:20].mean()
                    ma_60 = prices['close'].mean()
                    momentum = (ma_20 / ma_60) - 1 # Positive = Uptrend
                    momentum_scores.append(momentum)
                else:
                    momentum_scores.append(0)
            except:
                momentum_scores.append(0)
                
        df['momentum'] = momentum_scores
        return df

    def score_and_rank(self, df):
        """Phase 2: Fundamental Component Scoring."""
        # Lower P/E & P/B is better
        df['val_score'] = (1 / df['pe_ratio']) + (1 / df['pb_ratio'])
        
        # Higher Growth & Yield is better
        df['growth_score'] = np.where(df['eps_growth'] > 0, df['eps_growth'] / 10, -5) # Heavy penalty for neg growth
        df['yield_score'] = df['dividend_yield'] / 2
        df['mom_score'] = np.where(df['momentum'] > 0, 5, 0) # +5 pts for positive trend
        
        # Aggregate composite
        df['composite_score'] = df['val_score'] + df['growth_score'] + df['yield_score'] + df['mom_score']
        
        # Sentiment Alpha Layer multiplier (Simulated extraction)
        # If Business Daily parsed sentiment is negative, apply 0.5x multiplier.
        df['composite_score'] = np.where(df['ticker'] == 'CIC', df['composite_score'] * 0.5, df['composite_score'])
        
        df = df.sort_values(by='composite_score', ascending=False).reset_index(drop=True)
        return df

    def apply_risk_cluster_constraint(self, ranked_df):
        """Phase 3: Portfolio Construction Rules."""
        selected = []
        cluster_counts = {k: 0 for k in self.cluster_limits.keys()}
        
        print("\n[RANKING & RISK FILTER] Constructing Q2 2026 Portfolio:")
        for _, row in ranked_df.iterrows():
            cluster = row['risk_cluster']
            ticker = row['ticker']
            score = row['composite_score']
            
            if cluster_counts.get(cluster, 0) < self.cluster_limits.get(cluster, 1):
                selected.append(ticker)
                cluster_counts[cluster] = cluster_counts.get(cluster, 0) + 1
                print(f"[+] ACQUIRE -> {ticker:<5} | Score: {score:.2f} | Cluster: {cluster}")
            else:
                print(f"[-] REJECT  -> {ticker:<5} | Score: {score:.2f} | Cluster Limit Reached ({cluster})")
                
        return selected

    def run_quarterly_rebalance(self):
        """Main execution sequence."""
        print("="*50)
        print("NSE INTELLIGENT OPERATING SYSTEM - EXECUTING")
        print("="*50)
        
        self.assess_macro_regime()
        if self.macro_regime == "Crisis":
            print("[!] CRITICAL: NASI < 200 SMA. Aborting Equity Allocation. Park capital in T-Bills.")
            return

        df = self.fetch_fundamental_factors()
        ranked_df = self.score_and_rank(df)
        final_portfolio = self.apply_risk_cluster_constraint(ranked_df)
        
        print("\n[FINAL POSTURE]")
        print("Target Allocation:", final_portfolio)
        print("="*50)

if __name__ == "__main__":
    os_kernel = NSEOperatingSystem()
    os_kernel.run_quarterly_rebalance()
