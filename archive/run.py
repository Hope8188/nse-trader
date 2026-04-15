"""
run.py - Master Runner
Usage:
  python run.py           → score + rank (uses existing DB data)
  python run.py --ingest  → full fresh ingest then score + rank
  python run.py --ingest --tickers EQTY KCB SCOM  → ingest specific tickers only
"""

import sqlite3
import sys
import os
from datetime import date

DB_FILE = "nse_os.db"


def init_db(conn):
    with open("schema.sql", "r") as f:
        conn.executescript(f.read())
    conn.commit()


def main():
    args = sys.argv[1:]
    do_ingest = "--ingest" in args

    # Specific tickers override
    specific = []
    if "--tickers" in args:
        idx = args.index("--tickers")
        specific = args[idx + 1:]

    conn = sqlite3.connect(DB_FILE)
    init_db(conn)

    if do_ingest:
        from universe import ingest_universe
        from fundamentals import ingest_fundamentals
        from macro import ingest_macro

        print("\n[PHASE 1] Universe ingestion...")
        ingest_universe(conn)

        print("\n[PHASE 2] Macro regime...")
        ingest_macro(conn)

        print("\n[PHASE 3] Fundamentals scrape...")
        if specific:
            ingest_fundamentals(conn, tickers=specific)
        else:
            ingest_fundamentals(conn)
    else:
        # Just check we have data
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM stocks WHERE is_liquid=1")
        n = cur.fetchone()[0]
        if n == 0:
            print("[!] Database empty. Run: python run.py --ingest")
            conn.close()
            return

    print("\n[PHASE 4] Scoring & Ranking all NSE stocks...")
    from engine import run
    run(conn)

    conn.close()


if __name__ == "__main__":
    main()
