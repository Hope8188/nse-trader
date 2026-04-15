import sqlite3
import os

DB_NAME = "nse_alpha.db"

def init_db():
    print(f"[*] Initializing NSE Operating System Database: {DB_NAME}")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # 1. Stocks Directory
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Stocks (
        ticker TEXT PRIMARY KEY,
        company_name TEXT,
        sector TEXT,
        risk_cluster TEXT
    )''')

    # 2. Daily Price Feed
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Daily_Prices (
        ticker TEXT,
        date DATE,
        open REAL,
        high REAL,
        low REAL,
        close REAL,
        volume INTEGER,
        PRIMARY KEY (ticker, date),
        FOREIGN KEY (ticker) REFERENCES Stocks(ticker)
    )''')

    # 3. Quarterly Fundamentals (for 7-Factor Model)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Quarterly_Financials (
        ticker TEXT,
        quarter TEXT, -- e.g., '2026-Q1'
        pe_ratio REAL,
        pb_ratio REAL,
        dividend_yield REAL,
        debt_to_equity REAL,
        eps_growth REAL,
        lcr_compliant BOOLEAN, -- Liquidity coverage ratio (Basel III)
        PRIMARY KEY (ticker, quarter),
        FOREIGN KEY (ticker) REFERENCES Stocks(ticker)
    )''')

    # 4. Macro Indicators (Regime Filter)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Macro_Indicators (
        date DATE PRIMARY KEY,
        cbr_rate REAL,
        inflation_rate REAL,
        fx_reserves REAL,
        nasi_close REAL,
        regime_classification TEXT -- 'Risk-On', 'Neutral', 'Defensive'
    )''')

    # 5. News Sentiment Log (VADER)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS News_Sentiment_Log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticker TEXT,
        date DATE,
        headline TEXT,
        sentiment_score REAL,
        FOREIGN KEY (ticker) REFERENCES Stocks(ticker)
    )''')

    conn.commit()
    conn.close()
    print("[+] Database initialized successfully.")

if __name__ == "__main__":
    init_db()
