import sqlite3
import os
import random
from textblob import TextBlob

DB_FILE = 'nse_os.db'

def setup_db():
    print("[*] Initializing V2 DB Schema...")
    conn = sqlite3.connect(DB_FILE)
    with open('schema.sql', 'r') as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()

def seed_environment():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # 1. Stocks
    stocks = [
        ('KPC', 'Kenya Pipeline Co', 'Infrastructure', True),
        ('EQTY', 'Equity Group', 'Banking', True),
        ('KCB', 'KCB Group', 'Banking', True),
        ('SCOM', 'Safaricom', 'Telecom', True),
        ('KNRE', 'Kenya Re-Insurance', 'Insurance', True),
        ('COOP', 'Co-operative Bank', 'Banking', True),
        ('BRIT', 'Britam Holdings', 'Insurance', True),
        ('CIC', 'CIC Insurance', 'Insurance', True),
        ('KEGN', 'KenGen', 'Energy', True),
        ('KPLC', 'Kenya Power', 'Energy', True)
    ]
    c.executemany("INSERT OR REPLACE INTO stocks VALUES (?, ?, ?, ?)", stocks)

    # 2. Fundamentals (Mocks reflective of Q2 2026 Analysis)
    # Ticker, Quarter, PE, PB, ROE, EPS_CAGR, DivYield, Payout, DebtEquity, LCR
    fundamentals = [
        ('KPC', '2026-Q2', 6.5, 1.2, 35.0, 25.0, 5.0, 40.0, 0.0, None), # Zero Debt, IPO
        ('EQTY', '2026-Q2', 3.63, 1.1, 28.0, 18.0, 7.2, 55.0, 1.2, 110.0),
        ('KCB', '2026-Q2', 4.1, 0.7, 22.0, 15.0, 8.5, 60.0, 1.4, 105.0),
        ('SCOM', '2026-Q2', 11.2, 3.4, 45.0, 12.0, 6.1, 80.0, 0.8, None),
        ('KNRE', '2026-Q2', 3.6, 0.5, 15.0, 8.0, 4.0, 45.0, 0.0, None),
        ('COOP', '2026-Q2', 4.5, 0.9, 21.0, 11.0, 9.8, 65.0, 1.3, 115.0),
        ('BRIT', '2026-Q2', 5.2, 0.8, 12.0, 25.0, 0.0, 0.0, 0.0, None),
        ('CIC', '2026-Q2', 6.1, 1.2, 8.0, -25.0, 0.0, 0.0, 0.0, None),
        ('KEGN', '2026-Q2', 6.8, 0.6, 14.0, 5.0, 9.8, 50.0, 0.9, None),
        ('KPLC', '2026-Q2', 3.9, 0.4, 9.0, 50.0, 0.0, 0.0, 1.8, None)
    ]
    c.executemany("INSERT OR REPLACE INTO quarterly_financials VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", fundamentals)

    # 3. Solvency for Insurers
    c.executemany("INSERT OR REPLACE INTO insurer_solvency VALUES (?, ?, ?)", [
        ('BRIT', 165.0, False),
        ('KNRE', 180.0, False),
        ('CIC', 140.0, True) # Profit warning / flag
    ])

    # 4. Macro Filter Seed for Q2 2026
    c.execute("INSERT OR REPLACE INTO macro_indicators VALUES (?, ?, ?, ?, ?, ?, ?, ?)", 
        ('2026-04-14', 8.75, 'stable', 3.8, 'stable', 5.5, 120.0, 'RISK_ON')
    )

    # 5. Foreign flows
    c.execute("INSERT OR REPLACE INTO foreign_flows VALUES (?, ?)", ('2026-04-06', 'BUY'))

    # 6. Sentiment Scrape Mock
    headlines = {
        'CIC': "CIC issues major profit warning due to medical claims pressure.",
        'KPC': "KPC massive IPO fully oversubscribed! Strong balance sheet.",
        'EQTY': "Equity Group sees strong regional loan growth."
    }
    for ticker, text in headlines.items():
        polarity = TextBlob(text).sentiment.polarity
        c.execute("INSERT OR REPLACE INTO news_sentiment VALUES (?, ?, ?, ?)", 
                 ('2026-04-14', ticker, polarity, 'standardmedia'))

    conn.commit()
    conn.close()
    print("[+] Scraper pipeline completed. Data Seeded.")

if __name__ == "__main__":
    setup_db()
    seed_environment()
