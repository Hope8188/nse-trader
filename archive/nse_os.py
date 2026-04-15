import sqlite3
import pandas as pd
import numpy as np

DB_FILE = "nse_os.db"

class NSEOperatingSystemV2:
    def __init__(self):
        self.conn = sqlite3.connect(DB_FILE)
        self.weights = {"VAL": 0.25, "QUAL": 0.15, "GRO": 0.15, "DIV": 0.15, 
                        "BAL": 0.10, "MOM": 0.10, "LIQ": 0.05, "SENT": 0.05}
    
    def fetch_universe(self):
        query = """
        SELECT q.ticker, s.cluster, q.pe_ratio, q.pb_ratio, q.roe, q.eps_cagr_3y, 
               q.dividend_yield, q.payout_ratio, q.debt_equity, q.lcr_ratio, 
               i.solvency_margin_ratio, i.ira_directives, n.polarity
        FROM quarterly_financials q
        JOIN stocks s ON q.ticker = s.ticker
        LEFT JOIN insurer_solvency i ON q.ticker = i.ticker
        LEFT JOIN news_sentiment n ON q.ticker = n.ticker
        """
        return pd.read_sql(query, self.conn)

    def calculate_scores(self, df):
        # 1. Valuation
        df['score_val'] = 10 - df['pe_ratio'] # Simplified Z-score proxy: low PE = high score
        
        # 2. Quality
        df['score_qual'] = np.where(df['roe'] >= 30, 10, np.where(df['roe'] < 10, 3, 6))
        
        # 3. Growth
        df['score_gro'] = np.where(df['eps_cagr_3y'] >= 20, 10, np.where(df['eps_cagr_3y'] > 0, 7, 0))
        
        # 4. Dividend
        df['score_div'] = df['dividend_yield']
        df['score_div'] = np.where(df['payout_ratio'] > 70, df['score_div'] - 2, df['score_div'])

        # 5. Balance Sheet
        df['score_bal'] = 10 - df['debt_equity']
        df['score_bal'] = np.where(df['ira_directives'] == 1, 0, df['score_bal']) # Penalize IRA flags for insurers
        
        # 6. Momentum & Liquidity (Simulated for script length)
        df['score_mom'] = 7.0 
        df['score_liq'] = 8.0 

        # 7. Sentiment
        df['score_sent'] = np.where(df['polarity'].notna(), np.interp(df['polarity'], [-1, 1], [0, 10]), 5)

        # Composite Generation
        df['composite'] = (
            df['score_val'] * self.weights['VAL'] +
            df['score_qual'] * self.weights['QUAL'] +
            df['score_gro'] * self.weights['GRO'] +
            df['score_div'] * self.weights['DIV'] +
            df['score_bal'] * self.weights['BAL'] +
            df['score_mom'] * self.weights['MOM'] +
            df['score_liq'] * self.weights['LIQ'] +
            df['score_sent'] * self.weights['SENT']
        )
        
        # Foreign flow momentum boost
        foreign = pd.read_sql("SELECT * FROM foreign_flows ORDER BY week_start DESC LIMIT 1", self.conn)
        if not foreign.empty and foreign.iloc[0]['net_flow_direction'] == 'BUY':
            df['composite'] = np.where(df['ticker'].isin(['EQTY', 'SCOM', 'KCB']), df['composite'] + 1.0, df['composite'])

        return df.sort_values(by="composite", ascending=False).reset_index(drop=True)

    def kelly_size(self, ticker, cluster):
        # f = ((b * win_rate) - (1 - win_rate)) / b * 0.5
        # Mocks history metrics natively
        stats = {
            "Banking": {"p": 0.65, "b": 2.0},
            "Insurance": {"p": 0.55, "b": 1.5},
            "Infrastructure": {"p": 0.70, "b": 2.5},
            "Telecom": {"p": 0.60, "b": 1.8},
            "Energy": {"p": 0.50, "b": 1.2}
        }
        s = stats.get(cluster, {"p": 0.5, "b": 1.0})
        f = ((s['b'] * s['p']) - (1 - s['p'])) / s['b'] * 0.5
        return round(max(f * 100, 0), 1)

    def execute(self):
        print("\n=== NSE OS v2.0 - Quarterly Rebalance ===")
        df = self.calculate_scores(self.fetch_universe())
        
        portfolio = []
        cluster_counts = {}
        
        print("\n--- Model Output ---")
        for _, row in df.iterrows():
            tkr = row['ticker']
            clr = row['cluster']
            score = row['composite']
            
            if cluster_counts.get(clr, 0) < 2 and len(portfolio) < 5:
                portfolio.append(tkr)
                cluster_counts[clr] = cluster_counts.get(clr, 0) + 1
                alloc = self.kelly_size(tkr, clr)
                print(f"[+] BUY -> {tkr:<5} | Score: {score:.2f} | Cluster: {clr:<15} | Target Size: {alloc}%")
            elif len(portfolio) < 5:
                print(f"[-] REJ -> {tkr:<5} | Score: {score:.2f} | Cluster limit hit ({clr})")
                
        print("\nFinal Optimal Portfolio:", portfolio)

if __name__ == "__main__":
    os = NSEOperatingSystemV2()
    os.execute()
