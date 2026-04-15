"""
fundamentals.py - Step 2: Per-Stock Fundamentals Scraper
Uses the page_url stored in stocks table (confirmed structure from adversarial test).
Scrapes: P/E, dividend yield, shares outstanding, market cap, momentum returns.
"""

import sqlite3
import requests
import re
import time
from bs4 import BeautifulSoup
from datetime import date

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0"}
DB_FILE = "nse_os.db"
DELAY = 0.6  # seconds between requests


def _parse_float(text):
    if not text:
        return None
    m = re.search(r"[-+]?\d+\.?\d*", str(text).replace(",", ""))
    return float(m.group()) if m else None


def _parse_big(text):
    """Convert '3.77B', '284B', '500M', '1.16T' to raw float."""
    if not text:
        return None
    t = str(text).strip().upper().replace(",", "")
    m = re.match(r"([\d.]+)\s*([TBKMG]?)", t)
    if not m:
        return None
    val = float(m.group(1))
    return val * {"T": 1e12, "B": 1e9, "G": 1e9, "M": 1e6, "K": 1e3, "": 1}.get(m.group(2), 1)


def scrape_stock(ticker, page_url):
    """
    Scrape one stock page. page_url example:
      https://afx.kwayisi.org/nse/eqty.html
    Returns dict of available metrics.
    """
    try:
        resp = requests.get(page_url, headers=HEADERS, timeout=12)
        if resp.status_code != 200:
            return None
    except Exception as e:
        print(f"  [!] {ticker}: {e}")
        return None

    text = BeautifulSoup(resp.text, "html.parser").get_text(separator=" ")

    def ex(pattern):
        m = re.search(pattern, text, re.IGNORECASE)
        return m.group(1).strip() if m else None

    # Momentum returns: site shows e.g. "1WK 4WK 3MO +7.5% -2.27% +8.66%"
    # and "6MO 1YR YTD +28.6% +66.7% +12.7%" as two separate table rows
    # Extract by finding the label then the next signed number
    def exn(label, txt=text):
        """Extract first signed number after label."""
        m = re.search(label + r"[^\d\-\+]{0,20}([-+]?\d+\.?\d*)", txt, re.IGNORECASE)
        return m.group(1) if m else None

    div_yield_raw = _parse_float(ex(r"Dividend Yield\s*([\d.]+)"))
    # Guard: yields > 25% are almost always data glitches or special dividends — flag
    div_yield_clean = div_yield_raw if (div_yield_raw is not None and div_yield_raw <= 25.0) else None
    if div_yield_raw and div_yield_raw > 25.0:
        print(f"    [!] {ticker}: yield {div_yield_raw}% flagged as anomalous — excluded from score")

    return {
        "ticker":        ticker,
        "pe_ratio":      _parse_float(ex(r"Price/Earning[^0-9\-]*([\d.]+)")),
        "div_per_share": _parse_float(ex(r"Dividend Per Share\s*([\d.]+)")),
        "div_yield":     div_yield_clean,
        "shares_out":    _parse_big(ex(r"Shares Outstanding\s*([\d.,]+[TBMK]?)")),
        "market_cap":    _parse_big(ex(r"Market Capitalization\s*([\d.,]+[TBMK]?)")),
        "ret_1wk":       _parse_float(exn(r"1WK")),
        "ret_4wk":       _parse_float(exn(r"4WK")),
        "ret_3mo":       _parse_float(exn(r"3MO")),
        "ret_6mo":       _parse_float(exn(r"6MO")),
        "ret_1yr":       _parse_float(exn(r"1YR")),
        "ret_ytd":       _parse_float(exn(r"YTD")),
    }


def ingest_fundamentals(conn, tickers=None):
    cur = conn.cursor()
    today = date.today().isoformat()
    quarter = f"{date.today().year}-Q{(date.today().month - 1) // 3 + 1}"

    if tickers is None:
        cur.execute("SELECT ticker, page_url FROM stocks WHERE is_liquid=1 AND page_url IS NOT NULL")
    else:
        placeholders = ",".join("?" * len(tickers))
        cur.execute(f"SELECT ticker, page_url FROM stocks WHERE ticker IN ({placeholders}) AND page_url IS NOT NULL", tickers)

    rows = cur.fetchall()
    print(f"[*] Scraping fundamentals for {len(rows)} stocks...")

    success = 0
    for ticker, page_url in rows:
        data = scrape_stock(ticker, page_url)
        if not data:
            print(f"  [-] {ticker}: no data")
            continue

        cur.execute("""
            INSERT OR REPLACE INTO fundamentals
            (ticker, quarter, date_updated, pe_ratio, div_per_share, div_yield,
             shares_outstanding, market_cap, ret_1wk, ret_4wk, ret_3mo,
             ret_6mo, ret_1yr, ret_ytd)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            ticker, quarter, today,
            data["pe_ratio"], data["div_per_share"], data["div_yield"],
            data["shares_out"], data["market_cap"],
            data["ret_1wk"], data["ret_4wk"], data["ret_3mo"],
            data["ret_6mo"], data["ret_1yr"], data["ret_ytd"],
        ))
        print(f"  [+] {ticker:<6} PE={data['pe_ratio']}  Yield={data['div_yield']}%  "
              f"1YR={data['ret_1yr']}%  Cap={data['market_cap']}")
        success += 1
        time.sleep(DELAY)

    conn.commit()
    print(f"[+] Fundamentals done: {success}/{len(rows)}")


if __name__ == "__main__":
    conn = sqlite3.connect(DB_FILE)
    ingest_fundamentals(conn)
    conn.close()
