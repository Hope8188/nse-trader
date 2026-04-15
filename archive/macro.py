"""
macro.py - Step 3: Live Macro Regime Ingestion
Scrapes CBK for the current policy rate and infers the market regime.
Falls back to a manually-audited baseline if CBK site is unreachable.
"""

import sqlite3
import requests
import re
from bs4 import BeautifulSoup
from datetime import date

DB_FILE = "nse_os.db"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0"}

# Audited Q2 2026 baseline — only used if live fetch fails
FALLBACK = {
    "cbr": 8.75,
    "cbr_trend": "stable",
    "inflation": 3.8,
    "shilling_stability": "stable",
    "gdp_growth_forecast": 5.5,
    "source": "fallback-q2-2026-audited",
}


def _classify_regime(cbr, cbr_trend, inflation, shilling):
    """
    Rule-based regime classifier. Returns one of:
    RISK_ON | NEUTRAL | DEFENSIVE | CRISIS
    """
    if cbr <= 10 and cbr_trend in ("falling", "stable") and inflation < 5 and shilling == "stable":
        return "RISK_ON"
    elif cbr <= 12 and inflation < 7:
        return "NEUTRAL"
    elif inflation >= 7 or shilling == "weak":
        return "DEFENSIVE"
    else:
        return "CRISIS"


def fetch_nasi(conn):
    """Get latest NASI close from the daily_prices table (proxy: SCOM as largest constituent)."""
    cur = conn.cursor()
    cur.execute("""
        SELECT close FROM daily_prices
        WHERE ticker = 'SCOM'
        ORDER BY date DESC LIMIT 1
    """)
    row = cur.fetchone()
    return row[0] if row else None


def scrape_cbk_rate():
    """
    Attempt to scrape the current CBR from the CBK website.
    Returns (rate_float, trend_str) or None on failure.
    """
    try:
        url = "https://www.centralbank.go.ke/monetary-policy/"
        resp = requests.get(url, headers=HEADERS, timeout=12)
        text = resp.text
        # Look for explicit Central Bank Rate
        m = re.search(r"Central Bank Rate[^0-9]*?(\d{1,2}\.\d{1,2})\s*(?:per\s*cent|%)", text, re.IGNORECASE)
        # Fallback to CBR abbreviation
        if not m:
            m = re.search(r"CBR[^0-9]*?(\d{1,2}\.\d{1,2})\s*(?:per\s*cent|%)", text, re.IGNORECASE)
        if m:
            rate = float(m.group(1))
            # Simple trend: if page mentions "reduced" or "cut" -> falling
            trend = "falling" if re.search(r"reduc|cut|lower", text, re.IGNORECASE) else "stable"
            return rate, trend
    except Exception:
        pass
    return None, None


def ingest_macro(conn):
    today = date.today().isoformat()
    cur = conn.cursor()

    # Check if we already have today's macro
    cur.execute("SELECT date FROM macro_indicators WHERE date = ?", (today,))
    if cur.fetchone():
        print(f"[*] Macro already up-to-date for {today}. Skipping.")
        return

    cbr, cbr_trend = scrape_cbk_rate()
    if cbr:
        source = "cbk.go.ke"
        print(f"[+] Live CBR scraped: {cbr}% ({cbr_trend})")
    else:
        print(f"[!] CBK scrape failed. Using audited fallback.")
        cbr = FALLBACK["cbr"]
        cbr_trend = FALLBACK["cbr_trend"]
        source = FALLBACK["source"]

    inflation = FALLBACK["inflation"]          # Stub — KNBS data not freely parseable
    shilling = FALLBACK["shilling_stability"]  # Stub — CBK FX page structure varies
    gdp = FALLBACK["gdp_growth_forecast"]

    regime = _classify_regime(cbr, cbr_trend, inflation, shilling)
    nasi = fetch_nasi(conn)

    cur.execute("""
        INSERT OR REPLACE INTO macro_indicators
        (date, cbr, cbr_trend, inflation, shilling_stability,
         gdp_growth_forecast, regime, nasi_close, nasi_sma200, source)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (today, cbr, cbr_trend, inflation, shilling, gdp, regime, nasi, None, source))

    conn.commit()
    print(f"[+] Macro ingested: Regime={regime}, CBR={cbr}%, Inflation={inflation}%")


if __name__ == "__main__":
    conn = sqlite3.connect(DB_FILE)
    ingest_macro(conn)
    conn.close()
